#ifndef DOGAGENT_RELAY_H
#define DOGAGENT_RELAY_H

#include <stdint.h>
#include <stdbool.h>

/* Callback for relay messages */
typedef void (*RelayMsgCallback)(const uint8_t *from_id, const uint8_t *data,
                                  size_t data_len, void *user_data);

/* Initialize relay connection */
int relay_init(const char *relay_url, const uint8_t my_id[16]);

/* Register callback for incoming messages */
void relay_set_callback(RelayMsgCallback cb, void *user_data);

/* Send message to remote via relay */
int relay_send(const uint8_t to_id[16], const uint8_t *data, size_t data_len);

/* Run relay event loop (blocking) */
void relay_run(void);

/* Disconnect from relay */
void relay_disconnect(void);

/* Check if connected */
bool relay_is_connected(void);

#endif /* DOGAGENT_RELAY_H */
