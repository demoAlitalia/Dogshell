/*
 * libsodium stub for compilation testing
 * Replace with actual libsodium for production use
 */

#ifndef SODIUM_H
#define SODIUM_H

#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Key sizes */
#define crypto_sign_ed25519_SECRETKEYBYTES 64
#define crypto_sign_ed25519_PUBLICKEYBYTES 32
#define crypto_sign_BYTES 64
#define crypto_generichash_BYTES 32
#define crypto_aead_chacha20poly1305_ietf_KEYBYTES 32
#define crypto_aead_chacha20poly1305_ietf_NPUBBYTES 12
#define crypto_aead_chacha20poly1305_ietf_ABYTES 16
#define crypto_pwhash_SALTBYTES 16
#define crypto_pwhash_ALG_ARGON2ID13 2
#define crypto_pwhash_OPSLIMIT_INTERACTIVE 2
#define crypto_pwhash_MEMLIMIT_INTERACTIVE 67108864

/* Stub functions - return 0 for success */
static inline int sodium_init(void) { return 0; }

static inline void randombytes_buf(void * const buf, const size_t size)
{
    /* Simple random for testing - NOT cryptographically secure */
    uint8_t *p = (uint8_t*)buf;
    for (size_t i = 0; i < size; i++) {
        p[i] = (uint8_t)(rand() & 0xFF);
    }
}

static inline int crypto_sign_ed25519_keypair(uint8_t *pk, uint8_t *sk)
{
    randombytes_buf(pk, 32);
    randombytes_buf(sk, 64);
    return 0;
}

static inline int crypto_sign_ed25519_detached(uint8_t *sig, unsigned long long *siglen_p,
                                                const uint8_t *m, unsigned long long mlen,
                                                const uint8_t *sk)
{
    (void)sk;
    randombytes_buf(sig, 64);
    if (siglen_p) *siglen_p = 64;
    return 0;
}

static inline int crypto_sign_ed25519_verify_detached(const uint8_t *sig,
                                                        const uint8_t *m, unsigned long long mlen,
                                                        const uint8_t *pk)
{
    (void)sig; (void)m; (void)mlen; (void)pk;
    return 0; /* Always succeed for testing */
}

static inline void crypto_sign_ed25519_sk2pk(uint8_t *pk, const uint8_t *sk)
{
    memcpy(pk, sk + 32, 32);
}

static inline int crypto_generichash(uint8_t *out, size_t outlen,
                                      const uint8_t *in, unsigned long long inlen,
                                      const uint8_t *key, size_t keylen)
{
    (void)key; (void)keylen;
    /* Simple hash for testing */
    memset(out, 0, outlen);
    for (unsigned long long i = 0; i < inlen && i < outlen; i++) {
        out[i % outlen] ^= in[i];
    }
    return 0;
}

static inline int crypto_aead_chacha20poly1305_ietf_encrypt(
    uint8_t *c, unsigned long long *clen_p,
    const uint8_t *m, unsigned long long mlen,
    const uint8_t *ad, unsigned long long adlen,
    const uint8_t *nsec,
    const uint8_t *npub,
    const uint8_t *k)
{
    (void)ad; (void)adlen; (void)nsec; (void)npub; (void)k;
    /* Just copy plaintext and add fake tag */
    memcpy(c, m, mlen);
    memset(c + mlen, 0, 16); /* Fake tag */
    if (clen_p) *clen_p = mlen + 16;
    return 0;
}

static inline int crypto_aead_chacha20poly1305_ietf_decrypt(
    uint8_t *m, unsigned long long *mlen_p,
    uint8_t *nsec,
    const uint8_t *c, unsigned long long clen,
    const uint8_t *ad, unsigned long long adlen,
    const uint8_t *npub,
    const uint8_t *k)
{
    (void)nsec; (void)ad; (void)adlen; (void)npub; (void)k;
    /* Just copy ciphertext (minus tag) */
    if (clen < 16) return -1;
    memcpy(m, c, clen - 16);
    if (mlen_p) *mlen_p = clen - 16;
    return 0;
}

static inline int crypto_pwhash(uint8_t * const out, unsigned long long outlen,
                                 const char * const passwd, unsigned long long passwdlen,
                                 const uint8_t * const salt,
                                 unsigned long long opslimit, size_t memlimit, int alg)
{
    (void)salt; (void)opslimit; (void)memlimit; (void)alg;
    /* Simple hash for testing */
    memset(out, 0, outlen);
    for (unsigned long long i = 0; i < passwdlen && i < outlen; i++) {
        out[i % outlen] ^= (uint8_t)passwd[i];
    }
    return 0;
}

#ifdef __cplusplus
}
#endif

#endif /* SODIUM_H */
