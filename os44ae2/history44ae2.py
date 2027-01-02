"""Sixteen online visits. A navigation commits only after successful layout."""
from layout44ae2 import *

def hook(a,n):
    h,j=a.h,a.r
    def hist(): h('49ba'+q(WORK+HISTORY))
    if n=='net_back':j('e9','back_j')
    if n=='right':
        h('83bdd003000000');j('0f85','forward_j')
    if n=='net_again':j('e9','reload_j')
    if n in ('load','from_files'):
        hist();h('49c70200000000 41c7420800000000')
    if n=='fetch_next':
        hist();h('41833a00');j('0f84','empty_j')
        h('418b4204 c1e009 8b8d04020000 41894c0214')
        Bytes.l(a,'empty_j')
        h('48bf'+q(WORK+LISTENERS)+'31c0 b900040000 f348ab')
    if n=='publish':
        h('83bdd003000000');j('0f84','local_j')
        hist();h('418b4204 898528050000 418b0a ffc9 29c1 898d2c050000')
        Bytes.l(a,'local_j')

def history(a):
    h,L,j=a.h,a.l,a.r
    def hist(): h('49ba'+q(WORK+HISTORY))
    def go(n):j('e9',n)
    def br(c,n):j('0f'+c,n)
    L('forward_j');hist();h('418b4204 ffc0 413b02');br('83','refresh_ui');go('restore_j')
    L('back_j');hist();h('418b4204 85c0');br('84','refresh_ui')
    h('ffc8');go('restore_j')
    L('reload_j');hist();h('418b4204')
    L('restore_j');h('8d4801 41894a08 c1e009 498d740210 8b06 4883c608 85c0');br('85','linked_j')
    h('488dbd30020000 6a0659 f348a5');go('fetch')
    L('linked_j');h('48bf'+q(WORK+LINKS)+'6a3059 f348a5 31d2');go('link_child')
    L('commit_j')
    if getattr(a,'extended_rx',False):
        h('89c2 6aec5e');go('js_entry')
    else:commit(a)

def commit(a):
    h,L,j=a.h,a.l,a.r
    def hist(): h('49ba'+q(WORK+HISTORY))
    def go(n):j('e9',n)
    def br(c,n):j('0f'+c,n)

    h('50');hist();h('418b4208 85c0');br('84','add_j')
    h('ffc8 41894204 41c7420800000000 c1e009 418b440214 3b0424');br('83','return_j')
    h('898504020000');go('return_j')
    L('add_j');h('418b02 85c0');br('84','write_j')
    h('418b4204 ffc0 83f810');br('82','write_j')
    h('498d7a10 488db700020000 b9c0030000 f348a5 ffc8')
    L('write_j');h('41894204 8d5001 418912 c1e009 498d7c0210')
    h('8b851c040000 ab 31c0 ab 83bd1c04000000');br('85','absolute_j')
    h('488db5d8030000 6a0659 f348a5');go('return_j')
    L('absolute_j');h('48be'+q(WORK+LAST)+'6a3059 f348a5')
    L('return_j');h('58 c3')
