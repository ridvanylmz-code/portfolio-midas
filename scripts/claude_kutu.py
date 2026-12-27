"""Claude'un okuyacağı özel kutu: dört hesabın adet, maliyet ve nakdi (yalnız okuma).

defter.py her işlem formundan ve gece kaydından sonra `docs/defter/data/claude_kutu.json`u yazar. Dosya herkese açık repoda durur ama içeriği
X25519 + HKDF + AES-256-GCM ile şifrelidir. Açık anahtar `defter/claude_pub.txt`; özel anahtar yalnız Rıdvan'ın özel panosundadır (repoda ve secret'larda yok).
Açma: `python3 teknik/haftalik.py hesaplar` (anahtar teknik/is/claude_anahtar.txt). Kutu tek yönlüdür: anahtarla hiçbir hesapta işlem yapılamaz.
"""
import base64
import json
import os

b64e, b64d = (lambda x: base64.b64encode(x).decode()), base64.b64decode


def _anahtar(ortak):
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.hkdf import HKDF
    return HKDF(algorithm=hashes.SHA256(), length=32, salt=None, info=b"portfolio-midas claude kutu v1").derive(ortak)


def uret():
    """(özel, açık) base64."""
    from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey
    k = X25519PrivateKey.generate()
    return b64e(k.private_bytes_raw()), b64e(k.public_key().public_bytes_raw())


def kapat(obj, acik):
    from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    g, iv = X25519PrivateKey.generate(), os.urandom(12)
    k = _anahtar(g.exchange(X25519PublicKey.from_public_bytes(b64d(acik))))
    return {"claude_kutu": 1, "epk": b64e(g.public_key().public_bytes_raw()), "iv": b64e(iv),
            "data": b64e(AESGCM(k).encrypt(iv, json.dumps(obj, ensure_ascii=False).encode(), None))}


def ac(env, ozel):
    from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    k = _anahtar(X25519PrivateKey.from_private_bytes(b64d(ozel.strip())).exchange(X25519PublicKey.from_public_bytes(b64d(env["epk"]))))
    return json.loads(AESGCM(k).decrypt(b64d(env["iv"]), b64d(env["data"]), None))
