# SPDX-License-Identifier: LGPL-2.1-or-later
# Local OnePlus 6 (enchilada) port: the Goodix GF5288 trusted app (gfp5288)
# and keymaster64's Gatekeeper over /dev/fpc_qsee, the QSEECOM client the
# local fpc-qsee kernel driver exposes. The driver loads the TA at probe; the
# gf5288-storage service answers the TA's file and RPMB callbacks.
import ctypes
import fcntl
import os
import struct
import time

DEVICE = '/dev/fpc_qsee'
RAW = 256
FMT = '<IIIIiIQ%ds%ds' % (RAW, RAW)
IOC_RAW = (3 << 30) | (struct.calcsize(FMT) << 16) | (0xBB << 8) | 4
IOC_IRQ = (3 << 30) | (8 << 16) | (0xBB << 8) | 2
IOC_RESET = (1 << 30) | (4 << 16) | (0xBB << 8) | 3

# Goodix OnePlus HAL commands (class 1 unless noted), with their payload sizes.
DETECT_SENSOR, INIT, INIT_FINISHED = (1000, 344), (1001, 168), (1005, 100)
PRE_ENROLL, ENROLL, CANCEL = (1006, 104), (1007, 176), (1009, 104)
AUTHENTICATE, SAVE, REMOVE = (1010, 120), (1012, 108), (1013, 188)
SET_ACTIVE_GROUP, ENUMERATE, IRQ = (1014, 356), (1015, 180), (1016, 0x45188)
SCREEN_ON, SCREEN_OFF = (1017, 96), (1018, 96)
SEND_HMAC_KEY = (109, 256)  # class 2

# IRQ mask bits and the progress fields of the IRQ payload.
MASK_FINGER_DOWN, MASK_FINGER_UP, MASK_IMAGE = 0x2, 0x4, 0x80
OFF_MASK, OFF_GID, OFF_FID, OFF_LEFT, OFF_STEP = 0x60, 0x44ec8, 0x44ecc, 0x44ed0, 0x4517c

# Goodix statuses the worker tells apart.
GF_OK, GF_NOT_MATCH, GF_PARTIAL, GF_DIRTY, GF_DUPLICATE = 0, 1006, 1011, 1012, 1013
GF_ALREADY_INITIALIZED = 1003
GF_RESET_AND_REINIT = 0x419

GROUP = 0
READY = '/run/phonewave-fingerprint/gf5288.ready'
# Left by a session that saw the finger lift: the sensor still listens.
LISTENING = '/run/phonewave-fingerprint/gf5288.listening'
LISTENING_AGE = 10
GROUP_PATH = b'/data/system/users/0/fpdata/\0'


class QseeError(OSError):
    pass


def _u32(p, o):
    return struct.unpack_from('<I', p, o)[0]


class Goodix:
    """One process's session with the already loaded gfp5288 trusted app."""

    def __init__(self, log=None):
        self.fd = os.open(DEVICE, os.O_RDWR | os.O_CLOEXEC)
        self.token = 1
        self.log = log or (lambda *a: None)

    def close(self):
        if self.fd >= 0:
            os.close(self.fd)
            self.fd = -1

    def invoke(self, command, payload=None, cls=1):
        cid, plen = command
        if payload is None:
            payload = ctypes.create_string_buffer(plen)
        t = time.time()
        lt = time.localtime(t)
        ms = ((lt.tm_hour * 60 + lt.tm_min) * 60 + lt.tm_sec) * 1000 + int((t % 1) * 1000)
        req = struct.pack('<IIQIII', self.token, cls, ms, cid, 0, plen).ljust(64, b'\0')
        self.token += 1
        buf = bytearray(struct.pack(FMT, 64, 64, plen, 0x14, 0, 0,
                                    ctypes.addressof(payload), req, b''))
        fcntl.ioctl(self.fd, IOC_RAW, buf)
        r = struct.unpack(FMT, buf)
        if r[4]:
            raise QseeError(f'command {cid}: scm {r[4]}')
        st = struct.unpack_from('<i', r[8])[0]
        # As the vendor HAL does after every command: a set first payload
        # byte asks for a chip reset; the chip then raises an interrupt that
        # the next IRQ command services, and the TA configures it again.
        # Without it the sensor stops arming for touches.
        if payload[0] != b'\0':
            self.log('trusted app asked for a chip reset after', cid)
            self.reset_chip()
        if st == GF_RESET_AND_REINIT:
            raise QseeError(f'command {cid}: the trusted app needs a reload (reload fpc_qsee)')
        return st, payload

    def reset_chip(self):
        fcntl.ioctl(self.fd, IOC_RESET, struct.pack('<I', 1))
        time.sleep(0.003)
        fcntl.ioctl(self.fd, IOC_RESET, struct.pack('<I', 0))
        time.sleep(0.06)

    def keymaster(self, req, rsp_len=1024):
        n = max(len(req), rsp_len)
        buf = ctypes.create_string_buffer(n)
        buf[0:len(req)] = req
        b = bytearray(struct.pack(FMT, len(req), rsp_len, n, 0, 0, 2,
                                  ctypes.addressof(buf), b'', b''))
        try:
            fcntl.ioctl(self.fd, IOC_RAW, b)
            r = struct.unpack(FMT, b)
            if r[4]:
                raise QseeError(f'keymaster: scm {r[4]}')
            return bytes(buf.raw[:rsp_len])
        finally:
            ctypes.memset(buf, 0, n)

    def wait_irq(self, ms):
        b = bytearray(struct.pack('<Ii', ms, 0))
        fcntl.ioctl(self.fd, IOC_IRQ, b)
        pending = struct.unpack('<Ii', b)[1]
        if pending:
            self.clear_irq()
        return pending

    def clear_irq(self):
        # The driver keeps an interrupt pending until a wait of 0 ms clears
        # it. Clear before the TA services the chip, so that an interrupt
        # raised meanwhile counts; without this every later wait returns at
        # once and the worker spins on the TA until a finger comes.
        fcntl.ioctl(self.fd, IOC_IRQ, bytearray(struct.pack('<Ii', 0, 0)))

    def _provision_auth_key(self):
        # keymaster64 hands the fingerprint TA the key it checks tokens with.
        req = struct.pack('<II', 0x205, 2)
        buf = bytearray(struct.pack(FMT, 8, 256, 0, 0, 0, 1, 0, req, b''))
        fcntl.ioctl(self.fd, IOC_RAW, buf)
        r = struct.unpack(FMT, buf)
        st = struct.unpack_from('<I', r[8])[0]
        if r[4] or st:
            raise QseeError(f'get_auth_token_key: scm {r[4]} status {st}')
        p = ctypes.create_string_buffer(256)
        p[0:256] = r[8]
        st, _ = self.invoke(SEND_HMAC_KEY, p, cls=2)
        ctypes.memset(p, 0, 256)
        if st:
            raise QseeError(f'send_hmac_key: {st}')

    def start(self):
        # The TA initializes once per load: a later session's DETECT answers
        # GF_ALREADY_INITIALIZED, and repeating INIT_FINISHED then kills the TA.
        # Even DETECT breaks it in a later session, so the first session leaves
        # READY behind; gf5288-load removes it before it loads the driver.
        if not os.path.exists(READY):
            st, _ = self.invoke(DETECT_SENSOR)
            if st == GF_ALREADY_INITIALIZED:
                raise QseeError('trusted app initialized without a ready mark; reload fpc_qsee')
            if st:
                raise QseeError(f'detect_sensor: {st}')
            for c in (INIT, INIT_FINISHED):
                st, _ = self.invoke(c)
                if st:
                    raise QseeError(f'init command {c[0]}: {st}')
            self._provision_auth_key()
            fd = os.open(READY, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_CLOEXEC, 0o600)
            os.close(fd)
        # Without screen-on the TA keeps the sensor a camera key and never images.
        st, _ = self.invoke(SCREEN_ON)
        if st:
            raise QseeError(f'screen_on: {st}')
        p = ctypes.create_string_buffer(SET_ACTIVE_GROUP[1])
        struct.pack_into('<I', p, 0x60, GROUP)
        p[0x64:0x64 + len(GROUP_PATH)] = GROUP_PATH
        st, _ = self.invoke(SET_ACTIVE_GROUP, p)
        if st:
            raise QseeError(f'set_active_group: {st}')

    def fresh_chip(self):
        """Make sure the chip listens, right before a session arms it. After
        a match, or once nobody served it for a while, the TA leaves it deaf:
        reset it and let the TA service the reset interrupt, so it is
        configured afresh. Only here, and not after a touch that just ended
        with a lift: with a reset at every session, probes included, the TA
        can end up refusing every image (1006, 1009), for all fingers."""
        try:
            age = time.time() - os.stat(LISTENING).st_mtime
            os.unlink(LISTENING)
        except FileNotFoundError:
            age = None
        if age is not None and 0 <= age < LISTENING_AGE:
            self.log('chip: still listening')
            if self.wait_irq(20):
                self.irq_events()
            return
        self.log('chip: reset')
        self.clear_irq()
        self.reset_chip()
        if self.wait_irq(300):
            self.irq_events()

    def still_listening(self):
        os.close(os.open(LISTENING, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_CLOEXEC, 0o600))
        os.utime(LISTENING)

    def cancel(self):
        try:
            self.invoke(CANCEL)
        except OSError:
            pass

    def pre_enroll(self):
        st, p = self.invoke(PRE_ENROLL)
        if st:
            raise QseeError(f'pre_enroll: {st}')
        return struct.unpack_from('<Q', p, 0x60)[0]

    def enroll(self, hat):
        p = ctypes.create_string_buffer(ENROLL[1])
        struct.pack_into('<I', p, 0x60, GROUP)
        p[0x69:0x69 + 69] = hat
        st, _ = self.invoke(ENROLL, p)
        return st

    def save(self, fid):
        p = ctypes.create_string_buffer(SAVE[1])
        struct.pack_into('<II', p, 0x60, GROUP, fid)
        st, _ = self.invoke(SAVE, p)
        return st

    def authenticate(self):
        p = ctypes.create_string_buffer(AUTHENTICATE[1])
        struct.pack_into('<I', p, 0x60, GROUP)
        st, _ = self.invoke(AUTHENTICATE, p)
        return st

    def enumerate(self):
        st, p = self.invoke(ENUMERATE)
        if st:
            raise QseeError(f'enumerate: {st}')
        count = min(_u32(p, 0x60), 10)
        return [f for f in (_u32(p, 0x8c + 4 * i) for i in range(count)) if f]

    def remove(self, fid):
        p = ctypes.create_string_buffer(REMOVE[1])
        struct.pack_into('<II', p, 0x60, GROUP, fid)
        st, _ = self.invoke(REMOVE, p)
        return st

    def irq_events(self):
        """Run the TA's interrupt handler once, as the HAL does, and return
        the events it reports. After a finger down the HAL calls again with
        the same buffer at once (step 2, the capture), and in steps 4 and 5."""
        p = ctypes.create_string_buffer(IRQ[1])
        struct.pack_into('<I', p, 0x44f45, 0x02000000)
        struct.pack_into('<Q', p, 0x44f49, 0)
        struct.pack_into('<I', p, 0x44f74, 0x200)
        struct.pack_into('<I', p, OFF_STEP, 1)
        events = []
        for i in range(6):
            if i and _u32(p, OFF_STEP) not in (2, 4, 5):
                break
            st, p = self.invoke(IRQ, p)
            mask = _u32(p, OFF_MASK)
            if mask or st:
                events.append(dict(status=st, mask=mask, fid=_u32(p, OFF_FID),
                                   left=struct.unpack_from('<H', p, OFF_LEFT)[0]))
        return events


# Gatekeeper in keymaster64 (TA 3.x): binary requests, offsets from the start
# of the request. The Android user ID is only a credential namespace; this
# TA keeps one record and verifies tokens for a low ID, so every native
# credential uses TA_UID whatever namespace the caller names.
TA_UID = 10
GK_ENROLL, GK_VERIFY = 0x1001, 0x1002
GK_VERIFICATION_FAILED = -30
HAT_SIZE = 69


class GatekeeperError(OSError):
    def __init__(self, status, what):
        super().__init__(f'{what}: {status}')
        self.status = status


def keymaster_handshake(g):
    rsp = g.keymaster(struct.pack('<I', 0x200), 64)
    if struct.unpack_from('<i', rsp)[0]:
        raise GatekeeperError(struct.unpack_from('<i', rsp)[0], 'keymaster version')
    rsp = g.keymaster(struct.pack('<6I', 0x207, 4, 5, 4, 5, 0), 64)
    if struct.unpack_from('<i', rsp)[0]:
        raise GatekeeperError(struct.unpack_from('<i', rsp)[0], 'keymaster handshake')


def handle_sid(handle):
    return struct.unpack_from('<Q', handle, 1)[0] if len(handle) >= 9 else 0


def gk_enroll(g, desired, current_handle=b'', current_password=b''):
    o1 = 0x20
    o2 = o1 + len(current_handle)
    o3 = o2 + len(current_password)
    req = bytearray(struct.pack('<8I', GK_ENROLL, TA_UID, o1, len(current_handle),
                                o2, len(current_password), o3, len(desired)))
    req += current_handle + current_password + desired
    try:
        rsp = g.keymaster(bytes(req), 1024)
    finally:
        req[:] = bytes(len(req))
    st, off, ln = struct.unpack_from('<iII', rsp)
    if st:
        raise GatekeeperError(st, 'enroll')
    if not 9 <= ln <= 4096 or off + ln > len(rsp):
        raise GatekeeperError(-1, 'enroll reply')
    return rsp[off:off + ln]


def gk_verify(g, handle, password, challenge):
    req = bytearray(struct.pack('<IIQIIII', GK_VERIFY, TA_UID, challenge, 0x20, len(handle),
                                0x20 + len(handle), len(password)))
    req += handle + password
    try:
        rsp = g.keymaster(bytes(req), 1024)
    finally:
        req[:] = bytes(len(req))
    st, off, ln = struct.unpack_from('<iII', rsp)
    if st:
        raise GatekeeperError(st, 'verify')
    tok = rsp[off:off + ln]
    if ln != HAT_SIZE or off + ln > len(rsp):
        raise GatekeeperError(-1, 'verify reply')
    version, ch, uid = struct.unpack_from('<BQQ', tok)
    kind = struct.unpack_from('>I', tok, 25)[0]
    if version or ch != challenge or uid != handle_sid(handle) or kind != 1 or not any(tok[37:]):
        raise GatekeeperError(-1, 'token check')
    return tok
