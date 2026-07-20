#ifndef DOGAGENT_RELAY_H
#define DOGAGENT_RELAY_H

#include <stdint.h>
#include <stdbool.h>

typedef void (*RelayMsgCallback)(const uint8_t *from_id, const uint8_t *data,
                                  size_t data_len, void *user_data);

int relay_init(const char *relay_url, const uint8_t my_id[16]);

void relay_set_callback(RelayMsgCallback cb, void *user_data);

int relay_send(const uint8_t to_id[16], const uint8_t *data, size_t data_len);

void relay_run(void);

void relay_disconnect(void);

bool relay_is_connected(void);

#endif 
