#ifndef DOGAGENT_CRYPTO_H
#define DOGAGENT_CRYPTO_H

#include <stdint.h>
#include <stddef.h>

#define CRYPTO_KEY_SIZE   32
#define CRYPTO_NONCE_SIZE 24
#define CRYPTO_SIGN_SIZE  64
#define CRYPTO_PUB_SIZE   32
#define CRYPTO_SECRET_SIZE 32

/* Initialize crypto subsystem (calls sodium_init) */
int crypto_init(void);

/* Generate Ed25519 keypair */
int crypto_keygen(uint8_t pub[CRYPTO_PUB_SIZE], uint8_t secret[CRYPTO_SECRET_SIZE]);

/* X25519 ECDH: derive shared secret from local secret + remote public */
int crypto_ecdh(uint8_t shared[CRYPTO_KEY_SIZE],
                const uint8_t local_secret[CRYPTO_SECRET_SIZE],
                const uint8_t remote_pub[CRYPTO_PUB_SIZE]);

/* AES-256-GCM encrypt: in -> out (in_len + 16 tag) */
int crypto_encrypt(uint8_t *out, size_t *out_len,
                   const uint8_t *in, size_t in_len,
                   const uint8_t key[CRYPTO_KEY_SIZE],
                   const uint8_t nonce[CRYPTO_NONCE_SIZE]);

/* AES-256-GCM decrypt: in -> out (in includes 16 tag) */
int crypto_decrypt(uint8_t *out, size_t *out_len,
                   const uint8_t *in, size_t in_len,
                   const uint8_t key[CRYPTO_KEY_SIZE],
                   const uint8_t nonce[CRYPTO_NONCE_SIZE]);

/* Ed25519 sign */
int crypto_sign(uint8_t sig[CRYPTO_SIGN_SIZE],
                const uint8_t *msg, size_t msg_len,
                const uint8_t secret[CRYPTO_SECRET_SIZE]);

/* Ed25519 verify */
int crypto_verify(const uint8_t sig[CRYPTO_SIGN_SIZE],
                  const uint8_t *msg, size_t msg_len,
                  const uint8_t pub[CRYPTO_PUB_SIZE]);

#endif /* DOGAGENT_CRYPTO_H */
