"""FR : Générateur historique ; ne reproduit pas le corpus industriel R2. Utiliser un dossier vide séparé.
EN : Historical generator; does not reproduce industrial R2. Use a separate empty directory.
"""
from pathlib import Path
import json, random, argparse, hashlib
from xml.sax.saxutils import escape
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors

# FR : Chaque domaine a cinq scénarios : actif, symptôme, mesure, unité, référence, action, responsable, preuve.
# EN : Each domain has five distinct scenarios: asset, symptom, metric, unit, baseline, action, owner, evidence.
DOMAINS = {
'industrial': [
('centrifugal pump','cavitation','inlet pressure','kPa',180,'inspect the suction strainer and verify liquid level','maintenance engineer','pressure trend and inspection report'),
('gearbox','bearing wear','vibration velocity','mm/s',4,'inspect lubrication and schedule bearing examination','reliability engineer','vibration spectrum and oil sample'),
('heat exchanger','fouling','differential pressure','kPa',35,'compare clean baseline and schedule cleaning','process engineer','flow and differential pressure trends'),
('air compressor','overheating','discharge temperature','deg C',90,'inspect cooling airflow and service history','maintenance supervisor','temperature log and service record'),
('hydraulic actuator','internal leakage','drift rate','mm/min',3,'isolate under approved procedure and inspect seals','hydraulic specialist','drift test and seal inspection')],
'cybersecurity': [
('identity gateway','repeated authentication failures','failed logins per hour','events/h',40,'review identity logs and revoke confirmed compromised sessions','identity analyst','authentication audit and session inventory'),
('endpoint fleet','unexpected process execution','unreviewed alerts','alerts',12,'isolate affected endpoint through approved response workflow','SOC analyst','endpoint telemetry and incident ticket'),
('backup service','restore validation failure','restore duration','minutes',90,'verify backup integrity and repeat controlled restore test','backup administrator','restore transcript and backup inventory'),
('mail gateway','suspicious attachment surge','quarantined messages','messages/h',25,'review quarantine and notify affected recipients','mail security analyst','message trace and quarantine report'),
('patch service','overdue updates','unpatched devices','devices',15,'prioritize approved patches and verify deployment','security engineer','asset inventory and patch compliance report')],
'regulatory': [
('supplier approval','expired qualification','review interval','days',180,'request renewed evidence before approval','compliance officer','qualification record and approval log'),
('document control','obsolete procedure use','retention period','months',36,'withdraw obsolete copies and confirm distribution','document controller','revision register and distribution log'),
('audit program','open corrective action','closure target','days',30,'assign accountable owner and review evidence','audit lead','finding register and closure record'),
('training register','missing competency evidence','renewal interval','months',12,'schedule reassessment and record completion','quality manager','training matrix and assessment record'),
('change control','unapproved deviation','review deadline','days',10,'route change through documented approval','change coordinator','deviation record and approval trail')],
'finance_insurance': [
('motor claims queue','delayed settlement','review target','days',12,'verify claim documentation and assign reviewer','claims specialist','claim register and review notes'),
('credit monitoring','incomplete exposure review','review interval','days',30,'reconcile exposure records before escalation','risk analyst','exposure report and reconciliation sheet'),
('payment reconciliation','unmatched transactions','exception threshold','transactions',20,'compare ledger and settlement records','finance controller','ledger extract and exception register'),
('policy renewal','missing renewal evidence','notice lead time','days',45,'check policy terms and issue approved reminder','policy administrator','renewal register and correspondence'),
('fraud review','unresolved anomaly','review target','hours',48,'review supporting records and document disposition','fraud analyst','case file and decision log')],
'software_it': [
('API gateway','slow requests','latency target','ms',250,'compare request traces and isolate slow dependency','backend engineer','trace export and service metrics'),
('job scheduler','queue backlog','queue age limit','seconds',120,'review worker capacity and retry history','platform engineer','queue metrics and worker logs'),
('database service','connection saturation','connection limit','connections',80,'inspect pool usage and query duration','database engineer','pool metrics and query report'),
('release pipeline','failed deployment','rollback target','minutes',15,'validate prior artifact and execute approved rollback','release engineer','deployment log and artifact manifest'),
('cache service','low hit rate','hit rate target','percent',85,'inspect key patterns and expiration configuration','SRE','cache metrics and configuration history')],
'logistics': [
('distribution hub','late dispatch','dispatch target','hours',8,'review loading schedule and carrier availability','dispatch coordinator','dispatch log and booking records'),
('cold storage','temperature excursion','upper temperature limit','deg C',6,'quarantine affected stock and review temperature history','warehouse quality lead','temperature log and stock register'),
('supplier lane','delivery delay','lead time target','days',7,'confirm supplier status and evaluate alternate routing','supply planner','purchase order and delivery history'),
('inventory zone','stock discrepancy','count variance limit','units',10,'perform independent recount and reconcile records','inventory controller','count sheet and stock ledger'),
('packing station','order mismatch','inspection sample size','orders',25,'review pick records and verify packing checklist','operations lead','pick list and inspection record')],
'human_resources': [
('onboarding process','missing induction record','completion target','days',10,'contact assigned mentor and complete induction checklist','HR coordinator','onboarding checklist and completion record'),
('training program','expired certification','renewal interval','months',12,'schedule refresher and validate attendance','learning coordinator','training register and attendance record'),
('leave workflow','pending request','response target','days',5,'route request to assigned approver','HR operations lead','request register and approval history'),
('recruitment pipeline','delayed feedback','feedback target','days',7,'request structured feedback from panel','recruitment coordinator','interview record and feedback form'),
('equipment allocation','missing handover','return target','days',3,'reconcile inventory and obtain handover confirmation','people operations lead','asset handover record and inventory')],
'customer_support': [
('billing desk','unresolved invoice dispute','response target','hours',24,'reconcile invoice and contract terms','billing specialist','invoice history and case notes'),
('device support','recurring setup failure','follow-up target','hours',12,'verify supported configuration and review diagnostic record','support engineer','setup log and case record'),
('returns desk','pending return','processing target','days',5,'verify return authorization and shipment status','returns coordinator','return register and carrier receipt'),
('service desk','unassigned ticket','assignment target','minutes',30,'route ticket using documented service category','service coordinator','ticket history and assignment log'),
('account helpdesk','access recovery delay','review target','hours',8,'verify identity through approved recovery procedure','account specialist','verification record and ticket history')],
'engineering': [
('structural bracket','excess deflection','deflection limit','mm',4,'review load case and verify model assumptions','structural engineer','analysis report and load specification'),
('pipe assembly','interface mismatch','alignment tolerance','mm',2,'compare interface drawings and inspection results','mechanical engineer','interface drawing and measurement record'),
('thermal enclosure','thermal excursion','temperature limit','deg C',65,'review boundary conditions and test configuration','thermal engineer','thermal test and analysis report'),
('electrical cabinet','clearance deviation','clearance requirement','mm',20,'review approved layout and inspection evidence','electrical engineer','layout drawing and inspection sheet'),
('instrument mount','resonance concern','frequency requirement','Hz',50,'compare modal analysis and measured response','systems engineer','modal report and vibration test')],
'procurement': [
('equipment tender','missing technical submission','submission window','days',30,'request clarification through approved channel','procurement specialist','submission register and clarification log'),
('service contract','late deliverable','review target','days',10,'verify milestone evidence and request recovery plan','contract manager','milestone register and delivery record'),
('supplier evaluation','incomplete scorecard','review interval','months',6,'collect approved evaluation evidence','supplier manager','scorecard and evaluation record'),
('framework agreement','unconfirmed renewal','notice lead time','days',60,'review agreement terms and confirm approval','commercial lead','agreement register and approval record'),
('bid assessment','unresolved deviation','clarification target','days',5,'document deviation and request formal response','tender analyst','deviation matrix and response log')]
}
TYPES=['baseline specification','superseded specification','incident report','response procedure','verification record','handover note','inspection report','review minutes','training brief','change proposal','risk assessment','monitoring plan','exception register','lessons learned','interface note','evidence checklist','status report','quality review','planning note','acceptance record']

def write_doc(path,title,meta,sections):
    if path.suffix=='.pdf':
        styles=getSampleStyleSheet(); styles['Title'].textColor=colors.HexColor('#16334a')
        story=[Paragraph(escape(title),styles['Title']),Paragraph(escape(meta),styles['Normal']),Spacer(1,12)]
        for heading,body in sections:
            story.extend([Paragraph(escape(heading),styles['Heading2']),Paragraph(escape(body),styles['BodyText'])])
        def footer(c,d):
            c.setFont('Helvetica',8); c.drawString(45,30,'SYNTHETIC DEMONSTRATION DATA - NOT FOR OPERATIONAL USE'); c.drawRightString(550,30,str(d.page))
        SimpleDocTemplate(str(path),pagesize=A4,leftMargin=48,rightMargin=48,topMargin=42,bottomMargin=48).build(story,onFirstPage=footer,onLaterPages=footer)
    else:
        md=path.suffix=='.md'; path.write_text(('# ' if md else '')+title+'\n\n'+meta+'\n\n'+'\n\n'.join(('## ' if md else '')+h+'\n'+b for h,b in sections)+'\n',encoding='utf-8')

def generate(root):
    rng=random.Random(42); manifest=[]; questions=[]
    for domain,scenarios in DOMAINS.items():
        folder=root/'data'/domain; folder.mkdir(parents=True,exist_ok=True)
        for i,(asset,symptom,metric,unit,baseline,action,owner,evidence) in enumerate(scenarios,1):
            prefix=f'{domain[:3].upper()}-{i:02d}'; current=baseline+max(1,baseline//10); case=f'{prefix}-CASE-27'; site=f'Site {chr(64+i)}'; refs=[]
            for j,kind in enumerate(TYPES):
                suffix='.pdf' if j%2==0 else ('.md' if j in (1,3,5,7,9,11) else '.txt')
                docid=f'{prefix}-{j+1:02d}'; filename=f'{docid}_{kind.replace(" ","_")}{suffix}'; refs.append(filename)
                title=f'{asset.title()} - {kind.title()}'
                status='SUPERSEDED' if j==1 else ('DRAFT - NOT APPROVED' if j==9 else 'ISSUED')
                meta=f'Document {docid} | {site} | Revision {"A" if j==1 else "B"} | {status} | Synthetic internal demonstration, 2026.'
                spec=f'{prefix}-01'; old=f'{prefix}-02'; proc=f'{prefix}-04'; incident=f'{prefix}-03'; verify=f'{prefix}-05'
                bodies=[
                f'The approved {metric} for the {asset} at {site} is {current} {unit}. Revision B replaces {old}. The accountable owner is the {owner}. This value applies only to asset family {prefix}.',
                f'Historical revision A specified {baseline} {unit} for {metric}. This value is obsolete; consult {spec} for current requirements. Retained for traceability only.',
                f'Case {case}: operators reported {symptom} affecting the {asset}. The initial observation was recorded at {site}. The response is governed by {proc}; verification is recorded separately in {verify}.',
                f'For confirmed {symptom}, the assigned {owner} must {action}. Record {evidence}. Refer to {spec} for the approved {metric}; do not substitute historical values.',
                f'For case {case}, the verification outcome was {"accepted" if i%2 else "pending further review"}. The evidence package contains {evidence}. The accountable reviewer was the {owner}.',
                f'The incoming team assumes responsibility for {case}. The {owner} reviews the open evidence package before declaring closure. Refer to {incident} and {verify}.',
                f'Inspection of the {asset} found {symptom} as the primary issue. Evidence was captured in {evidence}. Inspection alone does not authorize a change to {spec}.',
                f'The review board discussed {case}. Participants agreed to retain the approved specification and request further evidence from the {owner} before any change.',
                f'Training covers recognition of {symptom}, correct record identification and escalation to the {owner}. Staff must use the issued response procedure {proc}.',
                f'A draft proposes a future {metric} of {current+max(1,baseline//5)} {unit}. This proposal is not approved and does not replace {spec}. No effective date has been assigned.',
                f'The primary risk associated with {symptom} is incomplete or delayed decision-making. Controls include traceable evidence and review by the {owner}.',
                f'Monitoring covers {metric} and associated evidence. The owner compares observations against the applicable specification {spec}, not against the draft change proposal.',
                f'Exception {case} remains in the register until the verification outcome in {verify} is reviewed. A new exception must have a distinct identifier and owner.',
                f'The review of {symptom} highlighted the importance of distinguishing draft and issued records. Future teams should preserve {evidence} and avoid unsupported conclusions.',
                f'The {asset} interface at {site} is governed by the local specification {spec}. Cross-site values must not be assumed applicable to this asset family.',
                f'Before review, gather {evidence}, identify {case}, confirm the document revision and record the responsible {owner}. Missing evidence must be explicitly reported.',
                f'The {asset} is included in the current reporting cycle. Status of {case} is tracked through {verify}; the status report itself is not a closure authorization.',
                f'Quality review checks that {evidence} is complete, identifiers match and superseded documents are not used as active requirements.',
                f'The next planning cycle allocates a review of the {asset} to the {owner}. Scheduling does not change the technical or procedural requirements in {spec}.',
                f'Acceptance of the evidence package requires a documented decision by the {owner}. Consult {verify} for the actual outcome of case {case}; no separate result is asserted here.'
                ]
                sections=[('Purpose and scope',f'This record concerns the {asset} at {site} under reference {prefix}. It is a fictional internal record for retrieval evaluation.'),('Controlled information',bodies[j]),('Record handling',f'Use document identifier {docid} when citing this record. Maintain the distinction between observations, proposed changes and approved requirements. The {owner} is the designated contact.'),('Related records',f'Current specification: {spec}. Response procedure: {proc}. Incident reference: {incident}. Verification record: {verify}.')]
                # FR : Longueur variée avec des consignes métier pertinentes plutôt que du remplissage répété.
                # EN : Varied length, with substantive domain-specific review prompts rather than repeated filler.
                if j in (3,10,11,15):
                    sections += [('Review workflow',f'Confirm that the record is associated with {site} and {prefix}. Review the available {evidence}. If the report describes {symptom}, follow the issued response procedure rather than an unapproved proposal.'),('Decision boundary',f'If the evidence is incomplete, refer the matter to the {owner}. Record which evidence is missing and distinguish the observed condition from any inferred cause. Do not assume an outcome solely from the existence of a case reference.')]
                path=folder/filename; write_doc(path,title,meta,sections)
                manifest.append(dict(corpus=domain,document_id=docid,path=path.relative_to(root).as_posix(),status=status,sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
            def qa(kind,q,a,indices):
                questions.append(dict(id=f'{prefix}-{kind}',corpus=domain,category=kind,question=q,expected_answer=a,expected_documents=[f'data/{domain}/{refs[x]}' for x in indices],answerable=bool(indices)))
            qa('revision',f'What is the currently approved {metric} for {prefix}, rather than the obsolete or draft value?',f'{current} {unit}',[0])
            qa('lexical',f'What issue was recorded in case {case}?',symptom,[2])
            qa('semantic',f'What should the responsible team do when {asset} at {site} exhibits {symptom}?',action,[3])
            qa('multi_source',f'For {case}, identify the reported problem and the recorded verification outcome.',f'{symptom}; {"accepted" if i%2 else "pending further review"}',[2,4])
            qa('unanswerable',f'What was the actual financial cost in euros of case {case}?',None,[])
    (root/'evals').mkdir(exist_ok=True)
    for path,rows in [(root/'evals'/'dataset.jsonl',questions),(root/'manifest.jsonl',manifest)]:
        path.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows),encoding='utf-8')
    print(f'{len(manifest)} documents; {len(questions)} evaluation questions')

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,default=Path('.')); a=p.parse_args(); a.output.mkdir(parents=True,exist_ok=True); generate(a.output)
