#ifndef DOGAGENT_BINDING_H
#define DOGAGENT_BINDING_H

#include <stdint.h>
#include <stdbool.h>

#define BINDING_MAGIC     0x42494E44  
#define BINDING_VERSION   1
#define BINDING_ID_SIZE   16
#define BINDING_KEY_SIZE  32

typedef struct {
    uint32_t magic;
    uint32_t version;
    uint8_t  dog_id[BINDING_ID_SIZE];
    uint8_t  master_id[BINDING_ID_SIZE];
    uint8_t  shared_key[BINDING_KEY_SIZE];  
    uint64_t created_at;
    uint8_t  signature[64];
} __attribute__((packed)) BindingInfo;

int binding_generate(BindingInfo *b,
                     const uint8_t dog_id[BINDING_ID_SIZE],
                     const uint8_t master_id[BINDING_ID_SIZE],
                     const uint8_t shared_key[BINDING_KEY_SIZE]);

int binding_save(const BindingInfo *b, const char *path, const char *passphrase);

int binding_load(BindingInfo *b, const char *path, const char *passphrase);

bool binding_exists(const char *path);

int binding_delete(const char *path);

#endif 
