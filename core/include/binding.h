#ifndef DOGAGENT_BINDING_H
#define DOGAGENT_BINDING_H

#include <stdint.h>
#include <stdbool.h>

#define BINDING_MAGIC     0x42494E44  /* "BIND" */
#define BINDING_VERSION   1
#define BINDING_ID_SIZE   16
#define BINDING_KEY_SIZE  32

typedef struct {
    uint32_t magic;
    uint32_t version;
    uint8_t  dog_id[BINDING_ID_SIZE];
    uint8_t  master_id[BINDING_ID_SIZE];
    uint8_t  shared_key[BINDING_KEY_SIZE];  /* X25519 shared secret */
    uint64_t created_at;
    uint8_t  signature[64];
} __attribute__((packed)) BindingInfo;

/* Generate a new binding (dog side) */
int binding_generate(BindingInfo *b,
                     const uint8_t dog_id[BINDING_ID_SIZE],
                     const uint8_t master_id[BINDING_ID_SIZE],
                     const uint8_t shared_key[BINDING_KEY_SIZE]);

/* Save binding to file (encrypted with passphrase) */
int binding_save(const BindingInfo *b, const char *path, const char *passphrase);

/* Load binding from file */
int binding_load(BindingInfo *b, const char *path, const char *passphrase);

/* Check if binding exists */
bool binding_exists(const char *path);

/* Delete binding file */
int binding_delete(const char *path);

#endif /* DOGAGENT_BINDING_H */
