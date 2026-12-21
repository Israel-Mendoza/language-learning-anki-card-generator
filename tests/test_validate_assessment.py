import copy, importlib.util, unittest
from pathlib import Path
p=Path(__file__).resolve().parents[1]/'scripts/validate_assessment.py'
spec=importlib.util.spec_from_file_location('validator',p); v=importlib.util.module_from_spec(spec); spec.loader.exec_module(v)
def base():
 return {'schema_version':2,'lesson_id':'x','title':'x','language':'French','source_notes':[],'recommendations_approved':False,'counts':{'active':0,'passive':0,'exclude':0,'review':1},'entries':[{'expression':'décider de','learning_unit_type':'verb_preposition_infinitive_frame','grammatical_frame':'décider de + infinitif','familiarity':'unknown','source_status':'unverified','source_presence':'unverified','exercise_evidence':{'status':'unknown','citations':[]},'frequency':{'value':'unknown','rationale':'','basis':'model_estimate'},'register':{'value':'unknown','rationale':'','basis':'model_estimate'},'learner_utility':{'value':'unknown','rationale':'TBD','basis':'not assessed'},'production_gap':'unknown','acquisition_direction':'undetermined','recommendation':'review','recommendation_rationale':'Pending checks','recommendation_basis':[],'review_reasons':['verify_source','assess_familiarity'],'provisional':True}]}
class ValidationTests(unittest.TestCase):
 def test_assessment_errors_include_standard_json_schema_failures(self):
  d=base(); d['source_notes']='should be an array'
  self.assertTrue(any('assessment.schema.json' in x for x in v.errors(d)))
 def test_v3_schema_declares_distinct_familiarity_and_direction(self):
  import json
  schema=json.loads((p.parents[1]/'schemas/assessment-v3.schema.json').read_text(encoding='utf8'))
  item=schema['properties']['entries']['items']['properties']
  self.assertEqual(schema['properties']['schema_version']['const'],3)
  self.assertIn('not_known',item['familiarity']['enum'])
  self.assertEqual(item['acquisition_direction']['enum'],['active_recall','passive_recognition','exclude','undetermined'])
 def test_v3_not_known_and_directions_are_valid(self):
  d=base(); d['schema_version']=3; e=d['entries'][0]; e.update(familiarity='not_known', acquisition_direction='active_recall', recommendation='active', recommendation_rationale='Useful target', recommendation_basis=['learner_utility']); d['counts']={'active':1,'passive':0,'exclude':0,'review':0}; self.assertEqual(v.errors(d),[])
 def test_v2_does_not_accept_not_known_or_v3_direction(self):
  d=base(); e=d['entries'][0]; e['familiarity']='not_known'; self.assertTrue(any('familiarity invalid for schema v2' in x for x in v.errors(d)))
  d=base(); d['entries'][0]['acquisition_direction']='passive_recognition'; self.assertTrue(any('acquisition_direction invalid for schema v2' in x for x in v.errors(d)))
 def test_v3_rejects_legacy_direction_label(self):
  d=base(); d['schema_version']=3; d['entries'][0]['acquisition_direction']='passive'; self.assertTrue(any('acquisition_direction invalid for schema v3' in x for x in v.errors(d)))
 def test_valid_review(self): self.assertEqual(v.errors(base()),[])
 def test_explicit_requires_citation_and_verified_source(self):
  d=base(); e=d['entries'][0]; e['exercise_evidence']['status']='explicitly_tested'; self.assertTrue(any('concrete' in x for x in v.errors(d)))
 def test_unknown_not_inferred_and_source_contradiction(self):
  d=base(); e=d['entries'][0]; e['source_presence']='verified'; self.assertTrue(any('unverified candidate' in x for x in v.errors(d)))
 def test_exercise_alone_cannot_drive_direction(self):
  d=base(); e=d['entries'][0]; e.update(source_status='verified',source_presence='verified',recommendation='active',recommendation_rationale='because tested',recommendation_basis=['exercise_evidence']); e['exercise_evidence']={'status':'explicitly_tested','citations':[{'source_id':'book','location':'p.1 ex.2','evidence':'word choice'}]}; d['counts']={'active':1,'passive':0,'exclude':0,'review':0}; self.assertTrue(any('sole recommendation basis' in x for x in v.errors(d)))
 def test_review_requires_actionable_reason(self):
  d=base(); d['entries'][0]['review_reasons']=[]; self.assertTrue(any('actionable' in x for x in v.errors(d)))
 def test_counts_must_match(self):
  d=base(); d['counts']['review']=0; self.assertTrue(any('counts mismatch' in x for x in v.errors(d)))
 def test_frame_required(self):
  d=base(); d['entries'][0]['grammatical_frame']=None; self.assertTrue(any('grammatical_frame required' in x for x in v.errors(d)))
 def test_model_estimate_requires_rationale(self):
  d=base(); d['entries'][0]['frequency']['value']='common'; self.assertTrue(any('.frequency estimate requires' in x for x in v.errors(d)))
 def test_colloquial_marker_can_be_recorded_as_informal_source_evidence(self):
  d=base(); e=d['entries'][0]; e['register']={'value':'informal','rationale':'The visible CLE International asterisk marks colloquial usage under the learner-provided publisher convention.','basis':'source_explicit'}
  self.assertEqual(v.errors(d),[])
 def test_register_annotations_require_asterisk_to_be_informal_source_explicit(self):
  d=base(); d['schema_version']=3; e=d['entries'][0]
  e['register_annotations']=[{'form':'génial*','value':'informal','basis':'source_explicit','rationale':'CLE asterisk convention.','marker':'*'},{'form':'extraordinaire','value':'unknown','basis':'unknown','rationale':'No marker; do not infer neutral.'}]
  self.assertEqual(v.errors(d),[])
  e['register_annotations'][0]['value']='unknown'
  self.assertTrue(any('CLE asterisk must be recorded' in x for x in v.errors(d)))
 def test_v3_recommendation_cannot_be_marked_approved_in_place(self):
  d=base(); d['schema_version']=3; d['recommendations_approved']=True
  self.assertTrue(any('approved-target manifest' in x for x in v.errors(d)))
 def test_v3_multiple_active_near_synonyms_need_distinct_contexts(self):
  d=base(); d['schema_version']=3; e=d['entries'][0]; e.update(recommendation='active',acquisition_direction='active_recall',provisional=True,near_synonyms=['prendre conscience de']); d['counts']={'active':1,'passive':0,'exclude':0,'review':0}
  other=copy.deepcopy(e); other.update(expression='prendre conscience de',near_synonyms=['décider de']); d['entries'].append(other); d['counts']['active']=2
  self.assertTrue(any('distinct non-empty alternative_context' in x for x in v.errors(d)))
  e['alternative_context']='Elle constate enfin son erreur.'; other['alternative_context']='Il comprend soudain pourquoi ils sont partis.'
  self.assertEqual(v.errors(d),[])
if __name__=='__main__': unittest.main()
