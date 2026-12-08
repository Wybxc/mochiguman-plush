"""Check exact vector cut/stitch shapes, page scale and integrated pattern coverage."""
import json, math, re, pathlib, itertools, xml.etree.ElementTree as ET
import numpy as np
from pypdf import PdfReader
from pypdf.generic import ContentStream
import mochi_core as m
R=pathlib.Path(__file__).resolve().parent.parent;O=R/'outputs';PT=72/25.4
stem='Mochiguman_30cm_V3_2'
pdf=PdfReader(str(O/(stem+'_A4_Cutting_Pattern.pdf')))
guide=PdfReader(str(O/(stem+'_Chinese_Assembly_Guide.pdf')))
assert len(pdf.pages)==14 and len(guide.pages)==7
layout={1:[],2:['A1'],3:['A1'],4:['A2'],5:['A2'],6:['B1','B2'],7:['B1','B2'],
        8:['B3'],9:['B3'],10:['C1','C2','C3'],11:['D','J'],12:['E','F'],13:['G'],14:['H1','H2','H3','H4']}
assert set(itertools.chain.from_iterable(layout.values()))==set(m.PIECES)
def paths(page):
    p=[];closed=False
    for vals,op in ContentStream(page.get_contents(),pdf).operations:
        if op in (b'm',b'l'):p.append(tuple(float(x)/PT for x in vals[:2]))
        if op==b'h':closed=True
        if op in (b'S',b's',b'f',b'F',b'f*',b'B',b'B*',b'b',b'b*',b'n'):
            if p:yield p,closed
            p=[];closed=False
def compare(points,reference,flip_y=False):
    a=np.asarray(points,float);b=np.asarray(reference,float)
    if a.shape!=b.shape:return float('inf')
    if flip_y:a[:,1]*=-1
    a-=a[0];b-=b[0]
    return float(np.max(np.abs(a-b)))
bars=[];pieces={}
for i,page in enumerate(pdf.pages,1):
    w,h=float(page.mediabox.width)/PT,float(page.mediabox.height)/PT
    assert abs(w-297)<.01 and abs(h-210)<.01
    pp=list(paths(page))
    b=[abs(a[0]-b[0]) for p,_ in pp for a,b in zip(p,p[1:]) if abs(a[1]-b[1])<.005 and abs(abs(a[0]-b[0])-50)<.005]
    assert b, f'no 50mm calibration line page {i}';bars.append(round(b[0],6))
    if i in [1,10]:
        squares=[m.bounds(p) for p,c in pp if c and len(p)==4]
        assert any(abs((x1-x0)-50)<.005 and abs((y1-y0)-50)<.005 for x0,y0,x1,y1 in squares)
    for pid in layout[i]:
        paths_closed=[p for p,c in pp if c]
        ref=m.cut_outline(pid)
        err=min(compare(p,ref,True) for p in paths_closed)
        assert err<.002,(i,pid,'CUT',err)
        sew_error=None
        if m.PIECES[pid][4]:
            sew_error=min(compare(p,m.PIECES[pid][1],True) for p in paths_closed)
            assert sew_error<.002,(i,pid,'SEW',sew_error)
        bbox=m.bounds(ref)
        pieces.setdefault(pid,{'qty':m.PIECES[pid][2],'box_mm':[round(bbox[2]-bbox[0],4),round(bbox[3]-bbox[1],4)],'pages':[]})
        pieces[pid]['pages'].append(i)
        pieces[pid]['pdf_max_vector_error_mm']=max(err,pieces[pid].get('pdf_max_vector_error_mm',0))
        if sew_error is not None:pieces[pid]['pdf_max_sewing_error_mm']=max(sew_error,pieces[pid].get('pdf_max_sewing_error_mm',0))
for page in guide.pages:
    assert abs(float(page.mediabox.width)/PT-210)<.01 and abs(float(page.mediabox.height)/PT-297)<.01
ns={'s':'http://www.w3.org/2000/svg'}
root=ET.parse(O/(stem+'_Pattern_Master.svg')).getroot()
assert root.attrib['width']=='850mm' and root.attrib['height']=='600mm'
assert root.attrib['viewBox']=='0 0 850 600'
groups={g.attrib['id']:g for g in root.findall('.//s:g',ns) if 'id' in g.attrib}
assert set(groups)==set(m.PIECES)
svg_boxes={}
def points_svg(el):
    return [tuple(map(float,x)) for x in re.findall(r'([-0-9.]+),([-0-9.]+)',el.get('d'))]
for pid,g in groups.items():
    pp=g.findall('s:path',ns)
    coords=points_svg(pp[0])
    err=compare(coords,m.cut_outline(pid))
    assert err<.001,(pid,'SVG CUT',err)
    bb=m.bounds(coords);assert bb[0]>=0 and bb[1]>=0 and bb[2]<=850 and bb[3]<=600
    svg_boxes[pid]=bb;pieces[pid]['svg_max_vector_error_mm']=err
    if m.PIECES[pid][4]:
        err=compare(points_svg(pp[1]),m.PIECES[pid][1]);assert err<.001,(pid,'SVG SEW',err)
        pieces[pid]['svg_max_sewing_error_mm']=err
# No two master cut outlines have overlapping bounding boxes.
for a,b in itertools.combinations(svg_boxes,2):
    a0,a1,a2,a3=svg_boxes[a];b0,b1,b2,b3=svg_boxes[b]
    assert min(a2,b2)<=max(a0,b0) or min(a3,b3)<=max(a1,b1),(a,b,'SVG overlap')
qty=sum(p[2] for p in m.PIECES.values()); assert qty==33
report={'version':'V3.2 integrated','print_pdf_pages':len(pdf.pages),'page_mm_landscape':[297,210],
        'calibration_bar_per_page_mm':bars,'guide_pdf_pages':len(guide.pages),'master_svg_mm':[850,600],
        'editable_pattern_groups':len(groups),'actual_cut_piece_quantity':qty,'pieces':pieces}
(R/'work/vector_output_check.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
print(json.dumps({k:v for k,v in report.items() if k!='pieces'},ensure_ascii=False,indent=2))
print('PASS: exact cut outlines and seam outlines in PDF/SVG, including C1/C2/C3.')
