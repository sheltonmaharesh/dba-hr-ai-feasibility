import copy, sys
from pptx import Presentation
from pptx.util import Pt, Emu
from pptx.dml.color import RGBColor
LS=float(sys.argv[3]) if len(sys.argv)>3 else 1.2
from pps_text import *
SRC='/mnt/user-data/uploads/129c2772-PPS_Template_to_be_used_for__final_submission.pptx'
p=Presentation(SRC)
S=list(p.slides)
def shape(slide,name): return next(s for s in slide.shapes if s.name==name)
def clear(tf):
    for para in list(tf.paragraphs)[1:]: para._p.getparent().remove(para._p)
    for r in list(tf.paragraphs[0].runs): r._r.getparent().remove(r._r)
    return tf.paragraphs[0]
def add_par(tf, first=False):
    return tf.paragraphs[0] if first else tf.add_paragraph()
def run(par, text, size, bold=False, italic=False, font='Arial'):
    r=par.add_run(); r.text=text; f=r.font; f.size=Pt(size); f.name=font; f.bold=bold; f.italic=italic; f.color.rgb=RGBColor(0xFF,0xFF,0xFF); return r
FS=float(sys.argv[1]) if len(sys.argv)>1 else 16
# slide 1
tf=shape(S[0],'Google Shape;139;p1').text_frame
tf.paragraphs[0].runs[0].text='Name: Shelton Sundersingh'
tf.paragraphs[1].runs[0].text='Walsh Student ID: MLOM19030'
for pr in tf.paragraphs[2:]:
    for r in pr.runs[1:]: r.text=''
# slide 2
tf=shape(S[1],'Google Shape;148;p2').text_frame; par=clear(tf)
run(par,GPS,FS); par.line_spacing=LS; par.space_after=Pt(FS*1.5); par=tf.add_paragraph(); run(par,SPS,FS); par.line_spacing=LS
# slide 3
tf=shape(S[2],'Google Shape;160;p3').text_frame; par=clear(tf); run(par,PURPOSE,FS+2); par.line_spacing=LS+0.2
# slide 4
tf=shape(S[3],'Google Shape;167;p4').text_frame; par=clear(tf); run(par,' '.join(SIG),FS); par.line_spacing=LS+0.1
# slide 5 references with hanging indent
tf=shape(S[4],'Google Shape;176;p5').text_frame; par=clear(tf)
RS=float(sys.argv[2]) if len(sys.argv)>2 else 11
for i,(a,t,inn,ital,rest) in enumerate(REFS):
    par=tf.paragraphs[0] if i==0 else tf.add_paragraph()
    pPr=par._p.get_or_add_pPr(); pPr.set('marL',str(Emu(457200))); pPr.set('indent',str(-457200))
    par.space_after=Pt(5); par.line_spacing=1.0
    run(par,a,RS); run(par,t,RS); 
    if inn: run(par,inn,RS)
    run(par,ital,RS,italic=True); run(par,rest,RS)
p.save('/home/user/pps/PPS_Draft1_Shelton_Sundersingh.pptx')
