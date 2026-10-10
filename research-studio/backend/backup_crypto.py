"""Authenticated private-backup envelope (AES-256-GCM + fixed-cost scrypt).

cryptography is optional and never provisioned automatically. The entire ZIP is
bounded to 128 MiB for this format; larger research homes need a reviewed backup
system. All format bytes including length are authenticated. No tunable KDF
parameters from an untrusted envelope are accepted.
"""
from __future__ import annotations
import os
import struct
from .common import require, StudioError

MAGIC = b'RSBACKUP\x00\x01'
MAX_BYTES = 128 * 1024 * 1024
HEADER_SIZE = len(MAGIC) + 16 + 12 + 8


def _primitives():
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
        from cryptography.exceptions import InvalidTag
    except ImportError:
        raise StudioError('encryption_unavailable', 'Install the reviewed optional cryptography dependency to use encrypted backups. No plaintext fallback.', 503)
    return AESGCM, Scrypt, InvalidTag


def require_available() -> None:
    """Refuse now if encrypted backups are unavailable -- before any passphrase prompt.

    ``_primitives`` is the single place that knows, so the CLI asks this first and
    fails with the real reason instead of collecting a passphrase twice (and only
    then reporting that the optional dependency is missing). There is no plaintext
    fallback on this path.
    """
    _primitives()


def _password(value: str) -> bytes:
    require(isinstance(value,str) and 12 <= len(value) <= 1024,
            'weak_passphrase', 'Use a unique passphrase of 12–1024 characters.')
    return value.encode('utf-8')


def seal(data: bytes, passphrase: str) -> bytes:
    require(isinstance(data,bytes) and len(data) <= MAX_BYTES, 'backup_limit', 'Encrypted backup exceeds the 128 MiB limit.',413)
    password=_password(passphrase); AESGCM,Scrypt,_=_primitives()
    salt=os.urandom(16); nonce=os.urandom(12)
    key=Scrypt(salt=salt,length=32,n=2**15,r=8,p=1).derive(password)
    header=MAGIC+salt+nonce+struct.pack('>Q',len(data))
    return header+AESGCM(key).encrypt(nonce,data,header)


def unseal(envelope: bytes, passphrase: str) -> bytes:
    require(isinstance(envelope,bytes) and HEADER_SIZE+16 <= len(envelope) <= MAX_BYTES+HEADER_SIZE+16,
            'invalid_envelope','Encrypted archive length is invalid.',413)
    require(envelope.startswith(MAGIC),'invalid_envelope','Unsupported encrypted backup format.')
    header=envelope[:HEADER_SIZE]; offset=len(MAGIC)
    salt=header[offset:offset+16]; nonce=header[offset+16:offset+28]
    length=struct.unpack('>Q',header[-8:])[0]
    require(length<=MAX_BYTES and len(envelope)==HEADER_SIZE+length+16,
            'invalid_envelope','Encrypted archive is truncated or has extra bytes.')
    password=_password(passphrase);AESGCM,Scrypt,InvalidTag=_primitives()
    key=Scrypt(salt=salt,length=32,n=2**15,r=8,p=1).derive(password)
    try: return AESGCM(key).decrypt(nonce,envelope[HEADER_SIZE:],header)
    except InvalidTag: raise StudioError('backup_authentication_failed','Wrong passphrase or modified archive. Nothing was restored.')
