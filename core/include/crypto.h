#ifndef DOGAGENT_CRYPTO_H
#define DOGAGENT_CRYPTO_H

#include <stdint.h>
#include <stddef.h>

#define CRYPTO_KEY_SIZE   32
#define CRYPTO_NONCE_SIZE 24
#define CRYPTO_SIGN_SIZE  64
#define CRYPTO_PUB_SIZE   32
#define CRYPTO_SECRET_SIZE 32

int crypto_init(void);

int crypto_keygen(uint8_t pub[CRYPTO_PUB_SIZE], uint8_t secret[CRYPTO_SECRET_SIZE]);

int crypto_ecdh(uint8_t shared[CRYPTO_KEY_SIZE],
                const uint8_t local_secret[CRYPTO_SECRET_SIZE],
                const uint8_t remote_pub[CRYPTO_PUB_SIZE]);

int crypto_encrypt(uint8_t *out, size_t *out_len,
                   const uint8_t *in, size_t in_len,
                   const uint8_t key[CRYPTO_KEY_SIZE],
                   const uint8_t nonce[CRYPTO_NONCE_SIZE]);

int crypto_decrypt(uint8_t *out, size_t *out_len,
                   const uint8_t *in, size_t in_len,
                   const uint8_t key[CRYPTO_KEY_SIZE],
                   const uint8_t nonce[CRYPTO_NONCE_SIZE]);

int crypto_sign(uint8_t sig[CRYPTO_SIGN_SIZE],
                const uint8_t *msg, size_t msg_len,
                const uint8_t secret[CRYPTO_SECRET_SIZE]);

int crypto_verify(const uint8_t sig[CRYPTO_SIGN_SIZE],
                  const uint8_t *msg, size_t msg_len,
                  const uint8_t pub[CRYPTO_PUB_SIZE]);

#endif 
