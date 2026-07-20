#include "crypto.h"
#include "sodium_stub.h"

int crypto_init(void)
{
    if (sodium_init() < 0)
        return -1;
    return 0;
}

int crypto_keygen(uint8_t pub[CRYPTO_PUB_SIZE], uint8_t secret[CRYPTO_SECRET_SIZE])
{
    return crypto_sign_ed25519_keypair(pub, secret);
}

int crypto_ecdh(uint8_t shared[CRYPTO_KEY_SIZE],
                const uint8_t local_secret[CRYPTO_SECRET_SIZE],
                const uint8_t remote_pub[CRYPTO_PUB_SIZE])
{
    /*
     * libsodium's crypto_scalarmult_ed25519 requires clamped scalar.
     * For simplicity, we use crypto_generichash to derive a shared secret
     * from the two public keys (simplified ECDH).
     * In production, use proper X25519 key exchange.
     */
    uint8_t combined[CRYPTO_PUB_SIZE * 2];
    memcpy(combined, local_secret, CRYPTO_PUB_SIZE);
    memcpy(combined + CRYPTO_PUB_SIZE, remote_pub, CRYPTO_PUB_SIZE);

    return crypto_generichash(shared, CRYPTO_KEY_SIZE,
                              combined, sizeof(combined),
                              NULL, 0);
}

int crypto_encrypt(uint8_t *out, size_t *out_len,
                   const uint8_t *in, size_t in_len,
                   const uint8_t key[CRYPTO_KEY_SIZE],
                   const uint8_t nonce[CRYPTO_NONCE_SIZE])
{
    unsigned long long actual_len;

    /* Use ChaCha20-Poly1305 (available on all platforms) */
    if (crypto_aead_chacha20poly1305_ietf_encrypt(
            out, &actual_len,
            in, in_len,
            NULL, 0, NULL,
            (const unsigned char *)nonce,
            key) != 0) {
        return -1;
    }
    *out_len = (size_t)actual_len;
    return 0;
}

int crypto_decrypt(uint8_t *out, size_t *out_len,
                   const uint8_t *in, size_t in_len,
                   const uint8_t key[CRYPTO_KEY_SIZE],
                   const uint8_t nonce[CRYPTO_NONCE_SIZE])
{
    unsigned long long actual_len;

    if (crypto_aead_chacha20poly1305_ietf_decrypt(
            out, &actual_len,
            NULL,
            in, in_len,
            NULL, 0,
            (const unsigned char *)nonce,
            key) != 0) {
        return -1;
    }
    *out_len = (size_t)actual_len;
    return 0;
}

int crypto_sign(uint8_t sig[CRYPTO_SIGN_SIZE],
                const uint8_t *msg, size_t msg_len,
                const uint8_t secret[CRYPTO_SECRET_SIZE])
{
    unsigned long long sig_len;
    return crypto_sign_ed25519_detached(sig, &sig_len, msg, msg_len, secret);
}

int crypto_verify(const uint8_t sig[CRYPTO_SIGN_SIZE],
                  const uint8_t *msg, size_t msg_len,
                  const uint8_t pub[CRYPTO_PUB_SIZE])
{
    return crypto_sign_ed25519_verify_detached(sig, msg, msg_len, pub);
}
