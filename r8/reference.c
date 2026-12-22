#define _GNU_SOURCE
#include <gtk/gtk.h>
#include <string.h>
#include <stdio.h>
typedef struct { char title[448], due[48]; unsigned char rank,done,reserved[14]; } Record;
typedef struct { GtkWidget *row,*task,*due,*priority,*done,*del; } Row;
static Record data[64];
static Row rows[64];
static GtkWidget *win,*list,*input,*search,*filter,*status,*empty;
static char *path;
#define OBJ(b,n) GTK_WIDGET(gtk_builder_get_object(b,#n))
#define SIGNAL(w,n,f,d) g_signal_connect(w,n,G_CALLBACK(f),d)
#define TEXT(w) gtk_entry_get_text(GTK_ENTRY(w))
#define SET(w,s) gtk_entry_set_text(GTK_ENTRY(w),s)
#define ACTIVE(w) gtk_toggle_button_get_active(GTK_TOGGLE_BUTTON(w))
#define INDEX(w) gtk_combo_box_get_active(GTK_COMBO_BOX(w))
static void message(const char *s){gtk_label_set_text(GTK_LABEL(status),s);}
static void refresh(void){
 int count=0,n=0,f=INDEX(filter);
 for(int i=0;i<64;i++){
  Row r=rows[i]; const char *s=TEXT(r.task);
  count+=!!*s;
  int v=*s && strcasestr(s,TEXT(search)) && (!f || (f==3 ? INDEX(r.priority)==1 : ACTIVE(r.done)+1==f));
  n+=v; gtk_widget_set_visible(r.row,v);
 }
 gtk_widget_set_visible(empty,!n);
 char msg[80]; snprintf(msg,sizeof msg,"%d visible   /   %d tasks",n,count); message(msg);
}
static void add(void){
 if(!*TEXT(input)){message("Enter a task first");return;}
 for(int i=0;i<64;i++)if(!*TEXT(rows[i].task)){
  SET(rows[i].due,"");gtk_combo_box_set_active(GTK_COMBO_BOX(rows[i].priority),0);gtk_toggle_button_set_active(GTK_TOGGLE_BUTTON(rows[i].done),0);
  SET(rows[i].task,TEXT(input)); SET(input,""); SET(search,"");
  gtk_combo_box_set_active(GTK_COMBO_BOX(filter),0);
  refresh(); gtk_widget_grab_focus(input);return;
 }
 message("Board full   ·   64 tasks");
}
static void remove_row(GtkWidget *w,Row *r){
 SET(r->task,""); SET(r->due,"");
 gtk_combo_box_set_active(GTK_COMBO_BOX(r->priority),0);
 gtk_toggle_button_set_active(GTK_TOGGLE_BUTTON(r->done),0);refresh();
}
static int persist(void){
 memset(data,0,sizeof data);
 for(int i=0;i<64;i++){
  Row r=rows[i];
  g_strlcpy(data[i].title,TEXT(r.task),448);g_strlcpy(data[i].due,TEXT(r.due),48);
  data[i].rank=INDEX(r.priority);data[i].done=ACTIVE(r.done);
 }
 int ok=g_file_set_contents_full(path,(char*)data,sizeof data,3,0600,NULL);
 message(ok?"Saved to disk":"Save failed   ·   check permissions");
 return ok;
}
static void save(void){refresh();persist();}
static gboolean close_window(void){if(persist())gtk_main_quit();return TRUE;}
static void quit(void){gtk_window_close(GTK_WINDOW(win));}
static void dark(GtkWidget *w){g_object_set(gtk_settings_get_default(),"gtk-application-prefer-dark-theme",ACTIVE(w),NULL);}
static void compact(GtkWidget *w){gtk_widget_set_name(win,ACTIVE(w)?"compact-view":"normal");}
static void focus(void){gtk_widget_grab_focus(search);}
static void fresh(void){gtk_widget_grab_focus(input);}
int main(void){
 if(!gtk_init_check(NULL,NULL))return 2;
 char *dir=g_build_filename(g_get_user_data_dir(),"pz004",NULL);
 if(g_mkdir_with_parents(dir,0700))return 2;
 path=g_build_filename(dir,"tasks.bin",NULL);
 if(g_file_test(path,G_FILE_TEST_EXISTS)){
  char *s;gsize size;
  if(!g_file_get_contents(path,&s,&size,NULL)||size!=sizeof data)return 2;
  memcpy(data,s,size);g_free(s);
  for(int i=0;i<64;i++)if(data[i].title[447]||data[i].due[47]||data[i].rank>2||data[i].done>1||
    !g_utf8_validate(data[i].title,-1,NULL)||!g_utf8_validate(data[i].due,-1,NULL))return 2;
 }
 GtkBuilder *b=gtk_builder_new_from_file("board.ui");
 win=OBJ(b,win);list=OBJ(b,list);input=OBJ(b,input);search=OBJ(b,search);
 filter=OBJ(b,filter);status=OBJ(b,status);empty=OBJ(b,empty);
 GtkCssProvider *css=gtk_css_provider_new();
 gtk_css_provider_load_from_path(css,"style.css",NULL);
 gtk_style_context_add_provider_for_screen(gdk_screen_get_default(),GTK_STYLE_PROVIDER(css),600);
 for(int i=0;i<64;i++){
  GtkBuilder *a=gtk_builder_new_from_file("row.ui");
  Row *r=&rows[i];
  *r=(Row){OBJ(a,row),OBJ(a,task),OBJ(a,due),OBJ(a,priority),OBJ(a,done),OBJ(a,del)};
  gtk_box_pack_start(GTK_BOX(list),r->row,FALSE,FALSE,0);
  SET(r->task,data[i].title);SET(r->due,data[i].due);
  gtk_combo_box_set_active(GTK_COMBO_BOX(r->priority),data[i].rank);
  gtk_toggle_button_set_active(GTK_TOGGLE_BUTTON(r->done),data[i].done);
  SIGNAL(r->del,"clicked",remove_row,r);SIGNAL(r->done,"toggled",refresh,NULL);
  SIGNAL(r->priority,"changed",refresh,NULL);
 }
 SIGNAL(OBJ(b,add),"clicked",add,NULL);SIGNAL(input,"activate",add,NULL);
 SIGNAL(OBJ(b,save),"clicked",save,NULL);SIGNAL(OBJ(b,dark),"toggled",dark,NULL);
 SIGNAL(OBJ(b,compact),"toggled",compact,NULL);SIGNAL(OBJ(b,quit),"clicked",quit,NULL);
 SIGNAL(OBJ(b,focus),"clicked",focus,NULL);SIGNAL(OBJ(b,new),"clicked",fresh,NULL);
 SIGNAL(win,"delete-event",close_window,NULL);SIGNAL(search,"changed",refresh,NULL);
 SIGNAL(filter,"changed",refresh,NULL);
 gtk_widget_show_all(win);fresh();refresh();gtk_main();
}
