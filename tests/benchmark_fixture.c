/* Trusted harness fixture for the source arm; never shared with the model. */
#include <gtk/gtk.h>
#include <stdio.h>
#include <stdbool.h>

static GtkWidget *first, *second, *result;
static const char *error_message = "Enter 1-9 digits in each field.";
static char output[80];

static bool parse(const char *s, unsigned *value) {
    *value = 0;
    unsigned count = 0;
    while (*s) {
        if (*s < '0' || *s > '9' || ++count > 9) return false;
        *value = *value * 10 + (unsigned)(*s++ - '0');
    }
    return count > 0;
}

static const char *sum(const char *a, const char *b) {
    unsigned x, y;
    if (!parse(a, &x) || !parse(b, &y)) return error_message;
    snprintf(output, sizeof(output), "Result: %u", x + y);
    return output;
}

static void add(GtkWidget *widget, gpointer data) {
    (void)widget; (void)data;
    gtk_label_set_text(GTK_LABEL(result),
        sum(gtk_entry_get_text(GTK_ENTRY(first)), gtk_entry_get_text(GTK_ENTRY(second))));
}
static void clear(GtkWidget *widget, gpointer data) {
    (void)widget; (void)data;
    gtk_entry_set_text(GTK_ENTRY(first), "");
    gtk_entry_set_text(GTK_ENTRY(second), "");
    gtk_label_set_text(GTK_LABEL(result), "Result: -");
}

int main(int argc, char **argv) {
    if (argc == 3) { puts(sum(argv[1], argv[2])); return 0; }
    gtk_init(NULL, NULL);
    GtkWidget *window = gtk_window_new(GTK_WINDOW_TOPLEVEL);
    gtk_window_set_title(GTK_WINDOW(window), "Project Zero / PZ-001");
    gtk_container_set_border_width(GTK_CONTAINER(window), 24);
    GtkWidget *box = gtk_box_new(GTK_ORIENTATION_VERTICAL, 12);
    gtk_container_add(GTK_CONTAINER(window), box);
    gtk_container_add(GTK_CONTAINER(box), gtk_label_new("Add two numbers"));
    first = gtk_entry_new(); second = gtk_entry_new();
    gtk_entry_set_placeholder_text(GTK_ENTRY(first), "First number");
    gtk_entry_set_placeholder_text(GTK_ENTRY(second), "Second number");
    gtk_container_add(GTK_CONTAINER(box), first);
    gtk_container_add(GTK_CONTAINER(box), second);
    GtkWidget *a = gtk_button_new_with_label("Add  +");
    GtkWidget *c = gtk_button_new_with_label("Clear");
    result = gtk_label_new("Result: -");
    gtk_container_add(GTK_CONTAINER(box), a);
    gtk_container_add(GTK_CONTAINER(box), c);
    gtk_container_add(GTK_CONTAINER(box), result);
    g_signal_connect(a, "clicked", G_CALLBACK(add), NULL);
    g_signal_connect(c, "clicked", G_CALLBACK(clear), NULL);
    g_signal_connect(window, "destroy", G_CALLBACK(gtk_main_quit), NULL);
    gtk_widget_show_all(window);
    gtk_main();
    return 0;
}
