"""Fill the Walsh PPS template keeping its own paragraph and run formatting (cloned from the template's placeholder text)."""
import copy, sys
from pptx import Presentation
from pptx.util import Pt
from pps_text import *
SRC='/mnt/user-data/uploads/129c2772-PPS_Template_to_be_used_for__final_submission.pptx'
SIZES=dict(zip(['p2','p3','p4','p5'],[float(x) for x in (sys.argv[1:5] if len(sys.argv)>4 else [22,22,22,18])]))
p=Presentation(SRC); S=list(p.slides)
A='{http://schemas.openxmlformats.org/drawingml/2006/main}'
def shape(slide,name): return next(s for s in slide.shapes if s.name==name)
def refill(tf, items, size):
    """items: list of paragraphs; each paragraph = list of (text, italic) runs, or None for an empty spacer paragraph."""
    paras=tf.paragraphs; p0=paras[0]._p
    r0=next(iter(p0.iter(A+'r')))
    tmpl_rpr=copy.deepcopy(r0.find(A+'rPr'))
    tmpl_p=copy.deepcopy(p0)
    for r in list(tmpl_p):
        if r.tag in (A+'r',A+'br',A+'fld'): tmpl_p.remove(r)
    body=p0.getparent()
    for para in paras: body.remove(para._p)
    for runs in items:
        np_=copy.deepcopy(tmpl_p)
        end=np_.find(A+'endParaRPr')
        for text,ital in (runs or []):
            r=copy.deepcopy(r0); 
            for c in list(r): r.remove(c)
            rp=copy.deepcopy(tmpl_rpr); rp.set('sz',str(int(size*100)))
            if ital: rp.set('i','1')
            else: rp.attrib.pop('i',None)
            r.append(rp); t=copy.deepcopy(r0.find(A+'t')); t.text=text; r.append(t)
            if end is not None: end.addprevious(r)
            else: np_.append(r)
        if end is not None: end.set('sz',str(int(size*100)))
        body.append(np_)
# slide 1: only the values after the labels
tf=shape(S[0],'Google Shape;139;p1').text_frame
tf.paragraphs[0].runs[0].text='Name: Shelton Maharesh Sundersingh'
tf.paragraphs[1].runs[0].text='Walsh Student ID: 0292777'
refill(shape(S[1],'Google Shape;148;p2').text_frame, [[(GPS,False)],None,[(SPS,False)]], SIZES['p2'])
refill(shape(S[2],'Google Shape;160;p3').text_frame, [[(PURPOSE,False)]], SIZES['p3'])
refill(shape(S[3],'Google Shape;167;p4').text_frame, [[(' '.join(SIG),False)]], SIZES['p4'])
# references: template alternates flush/tab-indented lines (a hanging-indent look); use a real hanging indent per entry
tf=shape(S[4],'Google Shape;176;p5').text_frame
refill(tf, [[(a+t+i,False),(it,True),(r,False)] for a,t,i,it,r in REFS], SIZES['p5'])
for para in tf.paragraphs:
    pPr=para._p.get_or_add_pPr(); pPr.set('marL','457200'); pPr.set('indent','-457200')
    para.line_spacing=1.0; para.space_after=Pt(6)  # template's 200% spacing cannot fit six references
p.save('/home/user/pps/PPS_Draft1_Shelton_Sundersingh.pptx')
