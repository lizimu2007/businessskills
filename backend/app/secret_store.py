"""Local secret storage for optional DeepSeek API keys.

On Windows the value is encrypted with DPAPI (per-user, so another Windows
account cannot decrypt it). On other platforms we fall back to an explicitly
labelled base64 blob because the project is primarily a local simulator; the
API never returns the plaintext key.
"""
from __future__ import annotations

import base64
import ctypes
import os
from ctypes import wintypes

PREFIX_DPAPI = "dpapi:v1:"
PREFIX_BASE64 = "b64:v1:"


class _DataBlob(ctypes.Structure):
    _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]


def _to_blob(data: bytes):
    buffer = ctypes.create_string_buffer(data)
    blob = _DataBlob(len(data), ctypes.cast(buffer, ctypes.POINTER(ctypes.c_char)))
    return blob, buffer


def _dpapi(data: bytes, protect: bool) -> bytes:
    crypt32 = ctypes.windll.crypt32
    kernel32 = ctypes.windll.kernel32
    blob_in, _buffer = _to_blob(data)
    blob_out = _DataBlob()

    crypt32.CryptProtectData.argtypes = [
        ctypes.POINTER(_DataBlob),
        wintypes.LPCWSTR,
        ctypes.POINTER(_DataBlob),
        ctypes.c_void_p,
        ctypes.c_void_p,
        wintypes.DWORD,
        ctypes.POINTER(_DataBlob),
    ]
    crypt32.CryptProtectData.restype = wintypes.BOOL
    crypt32.CryptUnprotectData.argtypes = [
        ctypes.POINTER(_DataBlob),
        ctypes.c_void_p,
        ctypes.POINTER(_DataBlob),
        ctypes.c_void_p,
        ctypes.c_void_p,
        wintypes.DWORD,
        ctypes.POINTER(_DataBlob),
    ]
    crypt32.CryptUnprotectData.restype = wintypes.BOOL
    kernel32.LocalFree.argtypes = [wintypes.HLOCAL]
    kernel32.LocalFree.restype = wintypes.HLOCAL

    if protect:
        ok = crypt32.CryptProtectData(
            ctypes.byref(blob_in), "AI Commerce Studio API Key", None, None, None, 0x1, ctypes.byref(blob_out)
        )
    else:
        ok = crypt32.CryptUnprotectData(
            ctypes.byref(blob_in), None, None, None, None, 0x1, ctypes.byref(blob_out)
        )
    if not ok:
        raise OSError("DPAPI operation failed")
    try:
        return ctypes.string_at(blob_out.pbData, blob_out.cbData)
    finally:
        kernel32.LocalFree(blob_out.pbData)


def protect_secret(plaintext: str) -> str:
    raw = plaintext.encode("utf-8")
    if not raw:
        return ""
    if os.name == "nt":
        try:
            return PREFIX_DPAPI + base64.b64encode(_dpapi(raw, True)).decode("ascii")
        except Exception:
            pass
    return PREFIX_BASE64 + base64.b64encode(raw).decode("ascii")


def unprotect_secret(token: str) -> str:
    if not token:
        return ""
    try:
        if token.startswith(PREFIX_DPAPI):
            raw = _dpapi(base64.b64decode(token[len(PREFIX_DPAPI) :]), False)
            return raw.decode("utf-8")
        if token.startswith(PREFIX_BASE64):
            return base64.b64decode(token[len(PREFIX_BASE64) :]).decode("utf-8")
    except Exception:
        return ""
    return ""


def mask_secret(secret: str) -> str:
    secret = (secret or "").strip()
    if not secret:
        return ""
    if len(secret) <= 8:
        return "****"
    return f"****{secret[-4:]}"
