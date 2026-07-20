#include "binding.h"
#include "crypto.h"
#include "sodium_stub.h"
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <time.h>

int binding_generate(BindingInfo *b,
                     const uint8_t dog_id[BINDING_ID_SIZE],
                     const uint8_t master_id[BINDING_ID_SIZE],
                     const uint8_t shared_key[BINDING_KEY_SIZE])
{
    memset(b, 0, sizeof(*b));
    b->magic = BINDING_MAGIC;
    b->version = BINDING_VERSION;
    memcpy(b->dog_id, dog_id, BINDING_ID_SIZE);
    memcpy(b->master_id, master_id, BINDING_ID_SIZE);
    memcpy(b->shared_key, shared_key, BINDING_KEY_SIZE);
    b->created_at = (uint64_t)time(NULL);
    return 0;
}

int binding_save(const BindingInfo *b, const char *path, const char *passphrase)
{
    /* Derive encryption key from passphrase using Argon2 */
    uint8_t enc_key[CRYPTO_KEY_SIZE];
    uint8_t salt[16] = {0}; /* Should use random salt in production */
    crypto_pwhash(enc_key, CRYPTO_KEY_SIZE,
                  passphrase, strlen(passphrase),
                  salt,
                  crypto_pwhash_OPSLIMIT_INTERACTIVE,
                  crypto_pwhash_MEMLIMIT_INTERACTIVE,
                  crypto_pwhash_ALG_ARGON2ID13);

    /* Encrypt the binding */
    uint8_t nonce[CRYPTO_NONCE_SIZE];
    randombytes_buf(nonce, CRYPTO_NONCE_SIZE);

    uint8_t ciphertext[sizeof(BindingInfo) + 16]; /* +16 for auth tag */
    size_t ct_len;
    if (crypto_encrypt(ciphertext, &ct_len,
                       (const uint8_t *)b, sizeof(*b),
                       enc_key, nonce) != 0) {
        return -1;
    }

    /* Write: salt(16) + nonce(24) + ciphertext */
    FILE *f = fopen(path, "wb");
    if (!f) return -1;

    fwrite(salt, 1, 16, f);
    fwrite(nonce, 1, CRYPTO_NONCE_SIZE, f);
    fwrite(ciphertext, 1, ct_len, f);
    fclose(f);
    return 0;
}

int binding_load(BindingInfo *b, const char *path, const char *passphrase)
{
    FILE *f = fopen(path, "rb");
    if (!f) return -1;

    /* Read salt, nonce, ciphertext */
    uint8_t salt[16];
    uint8_t nonce[CRYPTO_NONCE_SIZE];
    if (fread(salt, 1, 16, f) != 16 ||
        fread(nonce, 1, CRYPTO_NONCE_SIZE, f) != CRYPTO_NONCE_SIZE) {
        fclose(f);
        return -1;
    }

    fseek(f, 0, SEEK_END);
    long file_size = ftell(f);
    long ct_len = file_size - 16 - CRYPTO_NONCE_SIZE;
    fseek(f, 16 + CRYPTO_NONCE_SIZE, SEEK_SET);

    uint8_t *ciphertext = malloc(ct_len);
    if (!ciphertext) { fclose(f); return -1; }
    if (fread(ciphertext, 1, ct_len, f) != (size_t)ct_len) {
        free(ciphertext); fclose(f); return -1;
    }
    fclose(f);

    /* Derive key from passphrase */
    uint8_t enc_key[CRYPTO_KEY_SIZE];
    crypto_pwhash(enc_key, CRYPTO_KEY_SIZE,
                  passphrase, strlen(passphrase),
                  salt,
                  crypto_pwhash_OPSLIMIT_INTERACTIVE,
                  crypto_pwhash_MEMLIMIT_INTERACTIVE,
                  crypto_pwhash_ALG_ARGON2ID13);

    /* Decrypt */
    size_t pt_len;
    if (crypto_decrypt((uint8_t *)b, &pt_len,
                       ciphertext, ct_len,
                       enc_key, nonce) != 0) {
        free(ciphertext);
        return -1;
    }
    free(ciphertext);

    /* Verify magic */
    if (b->magic != BINDING_MAGIC) return -1;
    return 0;
}

bool binding_exists(const char *path)
{
    FILE *f = fopen(path, "rb");
    if (!f) return false;
    fclose(f);
    return true;
}

int binding_delete(const char *path)
{
    return remove(path);
}
