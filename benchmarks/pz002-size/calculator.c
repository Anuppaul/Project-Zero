// PZ-002 comparison build, Linux x86-64. SPDX-License-Identifier: Apache-2.0
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#if __has_include(<gtk/gtk.h>)
#include <gtk/gtk.h>
#else
#include "runtime.h"
#endif

static char entry[64]="0", history[64], op;
static double acc;
static enum { EDIT, WAIT, RESULT, ERROR_STATE } mode;
static GtkWidget *screen, *pending;

static void fail(const char *message) {
    strcpy(entry,message);
    mode=ERROR_STATE;
    op=history[0]=0;
}
static void show(double x) {
    if (!isfinite(x)) fail("Overflow");
    else g_ascii_formatd(entry,sizeof entry,"%.12g",x==0 ? 0 : x);
}
static void press(int k) {
    int numeric=(k>='0' && k<='9') || k=='.';
    if (k=='C') {
        strcpy(entry,"0");
        mode=EDIT;
        acc=op=history[0]=0;
        return;
    }
    if (mode==ERROR_STATE && !numeric) return;
    if (numeric) {
        if (mode!=EDIT) strcpy(entry,"0");
        mode=EDIT;
        size_t n=strlen(entry);
        if (n>=15 || (k=='.' && strchr(entry,'.'))) return;
        if (k!='.' && !strcmp(entry+(entry[0]=='-'),"0")) n--;
        entry[n]=k;
        entry[n+1]=0;
        return;
    }
    if (k=='B') {
        if (mode==EDIT) {
            entry[strlen(entry)-1]=0;
            if (!*entry || !strcmp(entry,"-")) strcpy(entry,"0");
        }
        return;
    }
    if (k=='N' || k=='%') {
        if (mode==WAIT) { strcpy(entry,"0"); mode=EDIT; }
        size_t len=strlen(entry);
        if (k=='%') { mode=RESULT; show(g_ascii_strtod(entry,NULL)/100); }
        else if (*entry=='-') memmove(entry,entry+1,len);
        else { memmove(entry+1,entry,len+1); *entry='-'; }
        return;
    }
    if (!k || k>127 || !strchr("+-*/=",k)) return;
    if (mode==WAIT && k=='=') return;
    if (mode!=WAIT) {
        double x=g_ascii_strtod(entry,NULL);
        if (op) {
            if (op=='/' && !x) { fail("Cannot divide by 0"); return; }
            show(op=='+' ? acc+x : op=='-' ? acc-x : op=='*' ? acc*x : acc/x);
            if (mode==ERROR_STATE) return;
            x=g_ascii_strtod(entry,NULL);
        }
        if (k=='=') {
            op=history[0]=0;
            mode=RESULT;
            show(x);
            return;
        }
        acc=x;
        mode=WAIT;
    }
    op=k;
    snprintf(history,sizeof history,"%.60s %c",entry,op);
}
static void dispatch(int k) {
    press(k);
    gtk_label_set_text((void*)screen,entry);
    gtk_label_set_text((void*)pending,history);
}
static void click(GtkWidget *w, void *data) {
    (void)w;
    dispatch((intptr_t)data);
}
static int keyboard(GtkWidget *w,GdkEventKey *e,void *data) {
    (void)w; (void)data;
    unsigned v=e->keyval;
    int k=(v==0xff0d || v==0xff8d) ? '=' : v==0xff08 ? 'B' :
          v==0xff1b ? 'C' : gdk_keyval_to_unicode(v);
    if (!k) return 0;
    dispatch(k);
    return 1;
}
static const char style[] =
"window{background:#10151f}grid>label{min-height:28px;color:#99b0c9;font:16px sans-serif}#display{color:#f8fafc;font:bold 28px sans-serif;padding:6px 4px 15px}button{background:#232e40;color:#f2f6fc;border:0;border-radius:14px;box-shadow:none;text-shadow:none;font:bold 22px sans-serif;padding:0}#tool{background:#35435c;color:#d8e5ff;font-size:18px}#op{background:#193e48;color:#64edda;font-size:25px}#equal{background:#58e4c9;color:#062d2c}button:hover,#tool:hover,#op:hover,#equal:hover{background:#476987;color:white}button:active,#tool:active,#op:active,#equal:active{background:#1a8079;color:white}";
int main(int argc,char **argv) {
    if (argc>1) {
        for (unsigned char *p=(unsigned char*)argv[1]; *p; p++) press(*p);
        puts(entry);
        return 0;
    }
    gtk_init(NULL,NULL);
    void *css=gtk_css_provider_new();
    gtk_css_provider_load_from_data(css,style,-1,NULL);
    gtk_style_context_add_provider_for_screen(gdk_screen_get_default(),css,800);
    GtkWidget *win=gtk_window_new(0);
    gtk_window_set_title((void*)win,"Project Zero / PZ-002");
    gtk_window_set_resizable((void*)win,0);
    gtk_container_set_border_width((void*)win,18);
    void *grid=gtk_grid_new();
    gtk_container_add((void*)win,grid);
    gtk_grid_set_column_homogeneous(grid,1);
    gtk_grid_set_column_spacing(grid,9);
    gtk_grid_set_row_spacing(grid,9);
    pending=gtk_label_new(history);
    screen=gtk_label_new(entry);
    gtk_label_set_xalign((void*)pending,1);
    gtk_label_set_xalign((void*)screen,1);
    gtk_widget_set_name(screen,"display");
    gtk_grid_attach(grid,pending,0,0,4,1);
    gtk_grid_attach(grid,screen,0,1,4,1);
    const char labels[][8]={"AC","⌫","%","÷","7","8","9","×","4","5","6","−","1","2","3","+","±","0",".","="};
    const char keys[]="CB%/789*456-123+N0.=";
    for (int i=0;i<20;i++) {
        GtkWidget *b=gtk_button_new_with_label(labels[i]);
        gtk_widget_set_size_request(b,76,64);
        if (i<3 || i%4==3) gtk_widget_set_name(b,i<3?"tool":i==19?"equal":"op");
        gtk_grid_attach(grid,b,i%4,i/4+2,1,1);
        g_signal_connect_data(b,"clicked",(void(*)(void))click,(void*)(intptr_t)keys[i],NULL,0);
    }
    g_signal_connect_data(win,"destroy",gtk_main_quit,NULL,NULL,0);
    g_signal_connect_data(win,"key-press-event",(void(*)(void))keyboard,NULL,NULL,0);
    gtk_widget_show_all(win);
    gtk_main();
    return 0;
}
