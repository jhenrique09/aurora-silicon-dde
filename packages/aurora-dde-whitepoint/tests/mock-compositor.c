// SPDX-License-Identifier: GPL-2.0-or-later
//
// A Wayland compositor that offers nothing but
// treeland_output_white_point_manager_v1 and prints every request, for the
// tests of the service. It answers like Treeland does: a state event after
// the first request and whenever the state changes.
//
// Usage: mock-compositor SOCKET [--unsupported] [--no-global]

#include "treeland-output-white-point-unstable-v1-server-protocol.h"

#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <wayland-server-core.h>

static int unsupported;

struct binding {
    int reported;
    uint32_t state;
};

static void report(struct wl_resource *resource, uint32_t state)
{
    struct binding *binding = wl_resource_get_user_data(resource);
    if (binding->reported && binding->state == state)
        return;
    binding->reported = 1;
    binding->state = state;
    treeland_output_white_point_manager_v1_send_state(resource, state);
}

static void handle_destroy(struct wl_client *client, struct wl_resource *resource)
{
    (void)client;
    wl_resource_destroy(resource);
}

static void handle_set_temperature(struct wl_client *client, struct wl_resource *resource,
                                   uint32_t temperature)
{
    (void)client;
    if (temperature < 1000 || temperature > 20000) {
        wl_resource_post_error(resource,
                               TREELAND_OUTPUT_WHITE_POINT_MANAGER_V1_ERROR_INVALID_TEMPERATURE,
                               "out of range");
        return;
    }
    printf("set %u\n", temperature);
    report(resource, unsupported ? TREELAND_OUTPUT_WHITE_POINT_MANAGER_V1_STATE_UNSUPPORTED
                                 : TREELAND_OUTPUT_WHITE_POINT_MANAGER_V1_STATE_APPLIED);
}

static void handle_unset(struct wl_client *client, struct wl_resource *resource)
{
    (void)client;
    printf("unset\n");
    report(resource, TREELAND_OUTPUT_WHITE_POINT_MANAGER_V1_STATE_UNSET);
}

static const struct treeland_output_white_point_manager_v1_interface implementation = {
    .destroy = handle_destroy,
    .set_temperature = handle_set_temperature,
    .unset = handle_unset,
};

static void resource_destroyed(struct wl_resource *resource)
{
    free(wl_resource_get_user_data(resource));
    printf("destroyed\n");
}

static void bind_manager(struct wl_client *client, void *data, uint32_t version, uint32_t id)
{
    (void)data;
    struct wl_resource *resource = wl_resource_create(
        client, &treeland_output_white_point_manager_v1_interface, (int)version, id);
    if (!resource) {
        wl_client_post_no_memory(client);
        return;
    }
    wl_resource_set_implementation(resource, &implementation,
                                   calloc(1, sizeof(struct binding)), resource_destroyed);
    printf("bound\n");
}

static int handle_signal(int number, void *data)
{
    (void)number;
    wl_display_terminate(data);
    return 0;
}

int main(int argc, char **argv)
{
    int global = 1;
    if (argc < 2) {
        fprintf(stderr, "usage: %s SOCKET [--unsupported] [--no-global]\n", argv[0]);
        return 2;
    }
    for (int i = 2; i < argc; i++) {
        if (strcmp(argv[i], "--unsupported") == 0)
            unsupported = 1;
        else if (strcmp(argv[i], "--no-global") == 0)
            global = 0;
    }
    setvbuf(stdout, NULL, _IOLBF, 0);

    struct wl_display *display = wl_display_create();
    if (!display || wl_display_add_socket(display, argv[1]) != 0) {
        fprintf(stderr, "cannot create the socket %s\n", argv[1]);
        return 1;
    }
    if (global)
        wl_global_create(display, &treeland_output_white_point_manager_v1_interface, 1, NULL,
                         bind_manager);
    struct wl_event_loop *loop = wl_display_get_event_loop(display);
    wl_event_loop_add_signal(loop, SIGTERM, handle_signal, display);
    wl_event_loop_add_signal(loop, SIGINT, handle_signal, display);
    printf("ready\n");
    wl_display_run(display);
    wl_display_destroy_clients(display);
    wl_display_destroy(display);
    return 0;
}
