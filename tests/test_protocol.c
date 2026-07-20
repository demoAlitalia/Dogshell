#include <stdio.h>
#include <string.h>
#include <assert.h>
#include "protocol.h"

/* Test header serialization/deserialization */
static void test_header_serialize(void)
{
    MsgHeader hdr, hdr2;
    uint8_t buf[sizeof(MsgHeader)];

    /* Create test header */
    hdr.magic = DOGAGENT_MAGIC;
    hdr.msg_id = 0x12345678;
    hdr.payload_len = 1024;
    hdr.msg_type = MSG_COMMAND;
    hdr.flags = 0x01;
    hdr.reserved = 0;

    /* Serialize */
    int ret = msg_header_serialize(&hdr, buf, sizeof(buf));
    assert(ret == sizeof(MsgHeader));

    /* Deserialize */
    ret = msg_header_deserialize(&hdr2, buf, sizeof(buf));
    assert(ret == sizeof(MsgHeader));

    /* Verify */
    assert(hdr2.magic == DOGAGENT_MAGIC);
    assert(hdr2.msg_id == 0x12345678);
    assert(hdr2.payload_len == 1024);
    assert(hdr2.msg_type == MSG_COMMAND);
    assert(hdr2.flags == 0x01);

    printf("  ✓ Header serialize/deserialize\n");
}

/* Test invalid magic */
static void test_invalid_magic(void)
{
    MsgHeader hdr;
    uint8_t buf[16];

    /* Fill with zeros (invalid magic) */
    memset(buf, 0, sizeof(buf));

    int ret = msg_header_deserialize(&hdr, buf, sizeof(buf));
    assert(ret == -1);

    printf("  ✓ Invalid magic detection\n");
}

/* Test message types */
static void test_message_types(void)
{
    assert(MSG_HEARTBEAT == 0x01);
    assert(MSG_BIND_REQUEST == 0x10);
    assert(MSG_BIND_ACCEPT == 0x11);
    assert(MSG_COMMAND == 0x20);
    assert(MSG_COMMAND_RESULT == 0x21);
    assert(MSG_STATUS_REQUEST == 0x30);
    assert(MSG_WOOF_BROADCAST == 0x40);

    printf("  ✓ Message type constants\n");
}

int main(void)
{
    printf("Protocol Tests:\n");
    test_header_serialize();
    test_invalid_magic();
    test_message_types();
    printf("All protocol tests passed!\n");
    return 0;
}
