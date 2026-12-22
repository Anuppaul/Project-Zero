// Minimal GTK 3 runtime declarations when development headers are absent.
// Linux x86-64. The event prefix only needs to expose the keyval field.
typedef struct _GtkWidget GtkWidget;
typedef struct { int type; void *window; signed char send_event; unsigned time,state,keyval; } GdkEventKey;
void gtk_init(int*,char***);
GtkWidget *gtk_window_new(int),*gtk_grid_new(void),*gtk_label_new(const char*),*gtk_button_new_with_label(const char*);
void gtk_window_set_title(void*,const char*),gtk_window_set_resizable(void*,int);
void gtk_container_set_border_width(void*,unsigned),gtk_container_add(void*,void*);
void gtk_grid_set_column_homogeneous(void*,int),gtk_grid_set_column_spacing(void*,unsigned),gtk_grid_set_row_spacing(void*,unsigned);
void gtk_grid_attach(void*,void*,int,int,int,int);
void gtk_label_set_xalign(void*,float),gtk_label_set_text(void*,const char*);
void gtk_widget_set_name(void*,const char*),gtk_widget_set_size_request(void*,int,int);
void gtk_widget_show_all(void*),gtk_main(void),gtk_main_quit(void);
void *gtk_css_provider_new(void),*gdk_screen_get_default(void);
int gtk_css_provider_load_from_data(void*,const char*,long,void*);
void gtk_style_context_add_provider_for_screen(void*,void*,unsigned);
unsigned gdk_keyval_to_unicode(unsigned);
unsigned long g_signal_connect_data(void*,const char*,void(*)(void),void*,void*,unsigned);
double g_ascii_strtod(const char*,char**);
char *g_ascii_formatd(char*,int,const char*,double);
