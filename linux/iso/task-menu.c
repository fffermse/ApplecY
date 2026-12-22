// GTK 3 module loaded only by Averon's Waybar. Keep the actual task button
// as the target, even when several windows have identical titles.
#include <gtk/gtk.h>
#include <string.h>

static gboolean russian;

static GtkWidget *find_label(GtkWidget *widget) {
    if (GTK_IS_LABEL(widget)) return *gtk_label_get_text(GTK_LABEL(widget)) ? widget : NULL;
    if (!GTK_IS_CONTAINER(widget)) return NULL;
    GList *children = gtk_container_get_children(GTK_CONTAINER(widget));
    GtkWidget *found = NULL;
    for (GList *p = children; p && !found; p = p->next)
        found = find_label(p->data);
    g_list_free(children);
    return found;
}

static void close_task(GtkWidget *item, GtkWidget *button) {
    if (!gtk_widget_get_mapped(button)) return;
    // Delegate to the panel's native middle-click action (request close).
    GdkEvent *event = g_object_get_data(G_OBJECT(item), "release");
    gboolean handled = FALSE;
    event->button.button = GDK_BUTTON_MIDDLE;
    g_signal_emit_by_name(button, "button-release-event", event, &handled);
}

static void properties(GtkWidget *item, GtkWidget *button) {
    GtkWidget *label = find_label(button);
    if (!label) return;
    GtkStyleContext *ctx = gtk_widget_get_style_context(button);
    const char *state = gtk_style_context_has_class(ctx, "minimized") ? (russian ? "Свёрнуто" : "Minimized") :
        gtk_style_context_has_class(ctx, "fullscreen") ? (russian ? "Во весь экран" : "Fullscreen") :
        gtk_style_context_has_class(ctx, "maximized") ? (russian ? "Развёрнуто" : "Maximized") :
        (russian ? "Обычное" : "Normal");
    GtkWidget *dialog = gtk_message_dialog_new(NULL, 0, GTK_MESSAGE_INFO, GTK_BUTTONS_CLOSE,
                                              "%s", gtk_label_get_text(GTK_LABEL(label)));
    gtk_window_set_title(GTK_WINDOW(dialog), "Window Properties");
    gtk_message_dialog_format_secondary_text(GTK_MESSAGE_DIALOG(dialog),
        russian ? "Состояние окна · %s\nРабочая среда · Averon" : "Window state · %s\nDesktop · Averon", state);
    g_signal_connect_swapped(dialog, "response", G_CALLBACK(gtk_widget_destroy), dialog);
    gtk_widget_show_all(dialog);
}

static gboolean released(GSignalInvocationHint *hint, guint n, const GValue *args, gpointer data) {
    GtkWidget *button = g_value_get_object(args);
    GdkEvent *event = g_value_get_boxed(args + 1);
    if (!GTK_IS_BUTTON(button) || !event || event->button.button != GDK_BUTTON_SECONDARY) return TRUE;
    GtkWidget *parent = gtk_widget_get_parent(button);
    if (!parent || g_strcmp0(gtk_widget_get_name(parent), "taskbar")) return TRUE;
    GtkWidget *menu = gtk_menu_new();
    GtkWidget *close = gtk_menu_item_new_with_label(russian ? "Закрыть" : "Close");
    GtkWidget *info = gtk_menu_item_new_with_label(russian ? "Свойства" : "Properties");
    gtk_menu_attach_to_widget(GTK_MENU(menu), button, NULL);
    gtk_menu_shell_append(GTK_MENU_SHELL(menu), close);
    gtk_menu_shell_append(GTK_MENU_SHELL(menu), info);
    g_object_set_data_full(G_OBJECT(close), "release", gdk_event_copy(event), (GDestroyNotify)gdk_event_free);
    g_signal_connect_object(close, "activate", G_CALLBACK(close_task), button, 0);
    g_signal_connect_object(info, "activate", G_CALLBACK(properties), button, 0);
    g_signal_connect_swapped(menu, "selection-done", G_CALLBACK(gtk_widget_destroy), menu);
    gtk_widget_show_all(menu);
    gtk_menu_popup_at_pointer(GTK_MENU(menu), event);
    return TRUE;
}

G_MODULE_EXPORT void gtk_module_init(gint *argc, gchar ***argv) {
    russian = g_str_has_prefix(g_get_language_names()[0], "ru");
    gpointer klass = g_type_class_ref(GTK_TYPE_WIDGET);
    g_signal_add_emission_hook(g_signal_lookup("button-release-event", GTK_TYPE_WIDGET), 0, released, NULL, NULL);
    g_type_class_unref(klass);
}
