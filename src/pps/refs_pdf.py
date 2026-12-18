import sys; sys.path.insert(0,'/home/user/pps')
from pps_text import *
from docx import Document
from docx.shared import Pt, Inches
d=Document(); st=d.styles['Normal']; st.font.name='Times New Roman'; st.font.size=Pt(12)
for s in d.sections: s.left_margin=s.right_margin=Inches(1)
d.add_heading('Dissertation Problem, Purpose and Significance (PPS)',1)
d.add_paragraph('Shelton Maharesh Sundersingh · Walsh College, Doctor of Business Administration · Student ID 0292777 · 18 December 2026')
p=d.add_paragraph(); p.add_run('Proposed title: ').bold=True; p.add_run(TITLE)
for h,t in [('1. General Problem Statement',GPS),('2. Specific Problem Statement',SPS),('3. Purpose Statement',PURPOSE),('4. Significance of the Study',' '.join(SIG))]:
    d.add_heading(h,2); d.add_paragraph(t)
d.add_heading('References',2)
for a,t,i,it,r in REFS:
    p=d.add_paragraph(); p.paragraph_format.left_indent=Inches(0.5); p.paragraph_format.first_line_indent=Inches(-0.5)
    p.add_run(a+t+i); p.add_run(it).italic=True; p.add_run(r)
d.add_heading('Citation evidence (what each source supports)',2)
ev=[('Srivastava et al. (2026)','GPS, SPS, Significance 1','Controlled experiment with seven audio language models rating job-interview-style speech; models rated non-American English speakers (notably Chinese and Nigerian accents) lower even when transcription was accurate. Peer-reviewed, EMNLP 2026.'),
('Bokkahalli Satish et al. (2026)','Significance 1','Peer-reviewed Interspeech 2026 study of three speech language models across 2,880 interactions; accent and gender interact to produce disparities in model judgments of speakers.'),
('Hickman et al. (2022)','SPS, Significance 2','Journal of Applied Psychology study of the reliability, validity and generalizability of automated (asynchronous) video interview assessments.'),
('Hunkenschroer & Lütge (2022)','GPS, Significance 2','Systematic review in the Journal of Business Ethics identifying fairness and discrimination as central ethical risks of AI-enabled recruiting and selection.'),
('Raghavan et al. (2020)','Significance 3','ACM FAccT study of vendor claims and bias-mitigation practices in algorithmic hiring; supports employer auditing of screening tools.'),
('Tippins, Oswald & McPhail (2021)','Significance 3','Personnel Assessment and Decisions article: AI-based selection tools often lack validity and adverse-impact evidence, creating scientific, legal and ethical concerns for employers.')]
t=d.add_table(rows=1,cols=3); t.style='Table Grid'
for c,h in zip(t.rows[0].cells,['Source','Cited in','What it supports']): c.text=h; c.paragraphs[0].runs[0].bold=True
for r in ev:
    for c,v in zip(t.add_row().cells,r): c.text=v
for row in t.rows:
    for c,w in zip(row.cells,[1.6,1.3,3.6]):
        c.width=Inches(w)
        for pp in c.paragraphs:
            for rr in pp.runs: rr.font.size=Pt(10)
d.add_heading('Novelty relative to Srivastava et al. (2026)',2)
for para in [
 'Srivastava et al. (2026) presented the same spoken answers in five English accents to seven audio language models and asked the models to rate the speakers. Their study is the closest prior work and supplies the public speech data this study re-uses.',
 'Their only use of transcripts was a quality check: they transcribed the audio (with GPT Audio) to show that transcription accuracy was similar across accents, concluding that the rating penalties were not caused by transcription errors (Section 2 and Appendix G of the paper). They did not ask the same model to assess the transcript, or the original script, as a separate input condition, and they report no audio-versus-transcript comparison of assessment scores.',
 'This study adds that comparison. The same model assesses the same answer three ways: as audio, as an automatic transcript, and as the reference script (the baseline). Any accent gap present in audio but absent in transcripts therefore isolates how a response sounds from what it says. Content scoring uses a candidate-assessment rubric with a wrong-question validity check, tested across multiple models. A literature search on 18 December 2026 (OpenAlex) found no peer-reviewed study of this design in recruitment; the nearest related work used human raters (Liu, 2026, master\'s thesis, Saint Mary\'s University).',
]: d.add_paragraph(para)
d.add_paragraph()
d.add_paragraph('All six references are peer-reviewed and were verified on 18 December 2026 against the OpenAlex scholarly database (authors, title, venue, volume, pages and DOI); the two 2026 papers were also retrieved and read in full.').runs[0].italic=True
d.save('PPS_Draft1_with_verified_references.docx')
t='PROPOSED TITLE: '+TITLE+'\n\nGENERAL PROBLEM STATEMENT\n'+GPS+'\n\nSPECIFIC PROBLEM STATEMENT\n'+SPS+'\n\nPURPOSE STATEMENT\n'+PURPOSE+'\n\nSIGNIFICANCE OF THE STUDY\n'+' '.join(SIG)+'\n\nREFERENCES\n'+'\n'.join(a+t_+i+it+r for a,t_,i,it,r in REFS)
open('/mnt/project-files/pps/PPS_Draft1_for_tool.txt','w').write(t)
