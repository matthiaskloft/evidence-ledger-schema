import copy
import hashlib
import json
import re
import unicodedata
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator
import yaml

SCHEMA = json.loads(
    (Path(__file__).resolve().parents[1] / "evidence-ledger.schema.json").read_text(
        encoding="utf-8"
    )
)
RECORD = {
    "id": "R-0001",
    "claim_id": "C-0001",
    "claim": "An illustrative claim.",
    "claim_type": "empirical",
    "contestable": False,
    "contestable_reason": "Example only",
    "anchor": {"exact": "An illustrative claim."},
    "key": "example2026",
    "no_identifier_reason": "Invented source",
    "relation": "background",
    "retrieved_via": "pdf",
    "provenance": {"by_type": "human", "by": "Test", "date": "2026-10-30"},
}


class SchemaTests(unittest.TestCase):
    def test_valid_schema(self):
        Draft202012Validator.check_schema(SCHEMA)

    def test_noncontestable_record(self):
        Draft202012Validator(SCHEMA).validate(RECORD)

    def test_contestable_claim_requires_evidence(self):
        record = copy.deepcopy(RECORD)
        record.update(contestable=True, locator={"page": 1})
        self.assertFalse(Draft202012Validator(SCHEMA).is_valid(record))

    def test_focus_requires_quote(self):
        self.assertFalse(Draft202012Validator(SCHEMA).is_valid({**RECORD, "quote_focus": "phrase"}))

    def test_masked_budget_header(self):
        validator = Draft202012Validator({"$ref": "#/$defs/header", "$defs": SCHEMA["$defs"]})
        header = {
            "schema_version": "0.5.2",
            "work": {"title": "Example", "type": "manuscript"},
            "level": "masked",
            "max_words": 5,
        }
        validator.validate(header)
        for changes in [
            {"level": "full"},
            {"level": "locator"},
            {"max_words": 0},
            {"max_words": 26},
        ]:
            with self.subTest(changes=changes):
                self.assertFalse(validator.is_valid({**header, **changes}))

    def test_private_record_fields(self):
        validator = Draft202012Validator(SCHEMA)
        validator.validate({**RECORD, "private": ["justification", "provenance.by"]})
        validator.validate({**RECORD, "private": ["zotero_link"]})  # absent field: no effect
        for private in [[], ["note", "note"], ["claim"], ["notes"], "note"]:
            with self.subTest(private=private):
                self.assertFalse(validator.is_valid({**RECORD, "private": private}))

    def test_withheld_header_fields(self):
        validator = Draft202012Validator({"$ref": "#/$defs/header", "$defs": SCHEMA["$defs"]})
        header = {"schema_version": "0.6.0", "work": {"title": "Example", "type": "manuscript"},
                  "level": "full"}
        validator.validate({**header, "withheld": ["note", "notes"]})
        validator.validate({**header, "withheld": ["description", "found_via.source"]})
        for withheld in [[], ["note", "note"], ["claim"], "notes"]:
            with self.subTest(withheld=withheld):
                self.assertFalse(validator.is_valid({**header, "withheld": withheld}))
        working = {k: v for k, v in header.items() if k != "level"}
        self.assertFalse(validator.is_valid({**working, "withheld": ["note"]}))

    def test_withheld_placeholder_text_validates(self):
        record = copy.deepcopy(RECORD)
        record["justification"] = "withheld"
        record["provenance"]["by"] = "withheld"
        record["private"] = ["justification", "provenance.by"]
        Draft202012Validator(SCHEMA).validate(record)

    def test_placeholder_in_every_text_field_validates(self):
        record = copy.deepcopy(RECORD)
        for field in ("note", "justification", "importance_reason", "contestable_reason",
                      "no_identifier_reason"):
            record[field] = "withheld"
        record["importance"] = "supporting"
        record["provenance"]["manuscript_rev"] = "withheld"
        record["found_via"] = {"route": "cited_in", "source": "withheld"}
        Draft202012Validator(SCHEMA).validate(record)

    def test_placeholder_justification_on_contestable_record_validates(self):
        record = copy.deepcopy(RECORD)
        del record["contestable_reason"]
        record.update(contestable=True, relation="supports", quote="An example passage.",
                      quote_hash="sha256-n2:" + "0" * 64, justification="withheld", locator={"page": 1},
                      private=["justification"])
        Draft202012Validator(SCHEMA).validate(record)

    def test_v052_ledger_unchanged(self):
        header = {"schema_version": "0.5.2", "work": {"title": "Example", "type": "manuscript"}}
        ledger_validator = Draft202012Validator({"$ref": "#/$defs/header", "$defs": SCHEMA["$defs"]})
        ledger_validator.validate(header)
        Draft202012Validator(SCHEMA).validate(RECORD)

    def artifact_record(self, evidence_type):
        record = copy.deepcopy(RECORD)
        del record['no_identifier_reason']
        record.update(evidence_type=evidence_type, contestable=True,
                      quote='estimate = -0.25', quote_hash='sha256-n2:' + '0' * 64,
                      justification='The located result states the estimate.',
                      retrieved_via=evidence_type)
        artifact = {'path': 'reports/result.txt', 'sha256': 'a' * 64,
                    'locator': 'Treatment row, estimate column'}
        if evidence_type == 'analysis_output':
            record['analysis'] = {'report': artifact, 'script': {'path': 'analysis.py'}}
        else:
            record['source_code'] = artifact
        return record

    def test_reference_default_and_legacy_field(self):
        validator = Draft202012Validator(SCHEMA)
        validator.validate({**RECORD, 'evidence_type': 'reference'})
        for changes in [{'evidence_kind': 'literature'}, {'evidence_type': 'literature'},
                        {'analysis': {}}, {'source_code': {}}, {'derived_from': []}]:
            with self.subTest(changes=changes):
                self.assertFalse(validator.is_valid({**RECORD, **changes}))

    def test_artifact_evidence_requirements(self):
        validator = Draft202012Validator(SCHEMA)
        for kind in ['analysis_output', 'source_code']:
            record = self.artifact_record(kind)
            validator.validate(record)
            field = 'analysis' if kind == 'analysis_output' else 'source_code'
            for missing in [field, 'quote', 'quote_hash', 'justification']:
                with self.subTest(kind=kind, missing=missing):
                    invalid = copy.deepcopy(record)
                    del invalid[missing]
                    self.assertFalse(validator.is_valid(invalid))
            for missing in ['path', 'sha256', 'locator']:
                invalid = copy.deepcopy(record)
                artifact = invalid[field]['report'] if field == 'analysis' else invalid[field]
                del artifact[missing]
                self.assertFalse(validator.is_valid(invalid))
            for value in ['', ' ', 'SHA256:' + 'a' * 64, 'a' * 63, 'A' * 64]:
                invalid = copy.deepcopy(record)
                artifact = invalid[field]['report'] if field == 'analysis' else invalid[field]
                artifact['sha256'] = value
                self.assertFalse(validator.is_valid(invalid))
            self.assertFalse(validator.is_valid({**record, 'locator': {'page': 1}}))
            noncontestable = {**record, 'contestable': False}
            for name in ['quote', 'quote_hash', 'justification']:
                del noncontestable[name]
            validator.validate(noncontestable)
            del noncontestable['contestable_reason']
            self.assertFalse(validator.is_valid(noncontestable))

    def test_analysis_script_and_dependencies(self):
        validator = Draft202012Validator(SCHEMA)
        record = self.artifact_record('analysis_output')
        del record['analysis']['script']
        validator.validate(record)
        validator.validate({**record, 'derived_from': ['R-0002']})
        for dependencies in [['C-0002'], ['R-0002', 'R-0002'], ['']]:
            self.assertFalse(validator.is_valid({**record, 'derived_from': dependencies}))
        for script in [{}, {'path': ' '}, {'path': 'a.py', 'sha256': 'bad'}]:
            invalid = copy.deepcopy(record)
            invalid['analysis']['script'] = script
            self.assertFalse(validator.is_valid(invalid))
        invalid = copy.deepcopy(record)
        invalid['source_code'] = invalid['analysis']['report']
        self.assertFalse(validator.is_valid(invalid))

    def test_contestable_reference(self):
        record = {**RECORD, 'contestable': True, 'quote': 'Illustrative passage',
                  'quote_hash': 'sha256-n2:' + '0' * 64,
                  'justification': 'Illustration', 'locator': {'section': 'Example'}}
        validator = Draft202012Validator(SCHEMA)
        validator.validate(record)
        del record['locator']
        self.assertFalse(validator.is_valid(record))

    def test_remote_artifact_and_script_locations(self):
        validator = Draft202012Validator(SCHEMA)
        for target in ['report', 'script', 'source_code']:
            record = self.artifact_record('source_code' if target == 'source_code' else 'analysis_output')
            artifact = record['source_code'] if target == 'source_code' else record['analysis'][target]
            del artifact['path']
            artifact['url'] = 'https://example.org/archive/v1/file.py'
            with self.subTest(target=target):
                validator.validate(record)
                artifact['path'] = 'local.py'
                self.assertFalse(validator.is_valid(record))
                del artifact['path']
                for url in ['', 'https://', 'http://example.org/file', 'file:///tmp/file',
                            'https://example.org/a b', 'relative/file.py']:
                    artifact['url'] = url
                    self.assertFalse(validator.is_valid(record))
                del artifact['url']
                self.assertFalse(validator.is_valid(record))
                artifact['path'] = 'https://example.org/file.py'
                self.assertFalse(validator.is_valid(record))
                for path in ['src/model.py', '../reports/result.txt', 'C:\\project\\model.py']:
                    artifact['path'] = path
                    validator.validate(record)

    def test_optional_script_locator(self):
        validator = Draft202012Validator(SCHEMA)
        for location in [{'path': 'analysis.py'}, {'url': 'https://example.org/v1/analysis.py'}]:
            record = self.artifact_record('analysis_output')
            script = record['analysis']['script'] = dict(location)
            validator.validate(record)
            for locator in ['estimate_treatment, lines 42–48', 'Notebook cell: treatment-estimate']:
                script['locator'] = locator
                validator.validate(record)
            for locator in ['', '   ', 42, {'line': 42}]:
                script['locator'] = locator
                self.assertFalse(validator.is_valid(record))

    def test_artifact_urls_and_hashes_reject_trailing_newlines(self):
        validator = Draft202012Validator(SCHEMA)
        for target in ['report', 'script', 'source_code']:
            for field, value in [('url', 'https://example.org/file.py'), ('sha256', 'a' * 64)]:
                for ending in ['\n', '\r\n']:
                    with self.subTest(target=target, field=field, ending=repr(ending)):
                        record = self.artifact_record('source_code' if target == 'source_code' else 'analysis_output')
                        artifact = record['source_code'] if target == 'source_code' else record['analysis'][target]
                        if field == 'url':
                            del artifact['path']
                        artifact[field] = value
                        validator.validate(record)
                        artifact[field] += ending
                        self.assertFalse(validator.is_valid(record))

    def inference_record(self, inference_type='synthesis'):
        record = copy.deepcopy(RECORD)
        for field in ['key', 'no_identifier_reason', 'contestable_reason']:
            del record[field]
        record.update(evidence_type='inference', inference_type=inference_type, contestable=True,
                      relation='supports', retrieved_via='inference',
                      argument='Both premises report higher soil moisture under mulch.')
        if inference_type != 'position':
            record['derived_from'] = ['R-0010', 'R-0011']
        return record

    def test_valid_inferences(self):
        validator = Draft202012Validator(SCHEMA)
        for inference_type in ['synthesis', 'transfer', 'deduction', 'position']:
            with self.subTest(inference_type=inference_type):
                validator.validate(self.inference_record(inference_type))
        position = self.inference_record('position')
        validator.validate({**position, 'argued_in': 'Discussion, section 4.2'})
        validator.validate({**position, 'derived_from': ['R-0010']})
        validator.validate({**self.inference_record(), 'relation': 'partially_supports'})
        noncontestable = {**self.inference_record(), 'contestable': False}
        self.assertFalse(validator.is_valid(noncontestable))
        validator.validate({**noncontestable, 'contestable_reason': 'Follows directly'})

    def test_inference_requirements(self):
        validator = Draft202012Validator(SCHEMA)
        for inference_type in ['synthesis', 'transfer', 'deduction']:
            record = self.inference_record(inference_type)
            for missing in ['argument', 'inference_type', 'derived_from']:
                with self.subTest(inference_type=inference_type, missing=missing):
                    self.assertFalse(validator.is_valid(
                        {k: v for k, v in record.items() if k != missing}))
            self.assertFalse(validator.is_valid({**record, 'argued_in': 'Discussion'}))
        position = self.inference_record('position')
        self.assertFalse(validator.is_valid({**position, 'argued_in': ' '}))
        del position['argument']
        self.assertFalse(validator.is_valid(position))
        for inference_type in ['synthesis', 'position']:
            for changes in [{'derived_from': []}, {'derived_from': ['C-0010']},
                            {'derived_from': ['R-0010', 'R-0010']}, {'inference_type': 'guess'},
                            {'argument': ' '}, {'relation': 'contrasts'}, {'relation': 'background'},
                            {'relation': 'method'}, {'retrieved_via': 'memory'}]:
                with self.subTest(inference_type=inference_type, changes=changes):
                    self.assertFalse(validator.is_valid(
                        {**self.inference_record(inference_type), **changes}))

    def test_inference_rejects_source_fields(self):
        validator = Draft202012Validator(SCHEMA)
        artifact = {'path': 'result.txt', 'sha256': 'a' * 64, 'locator': 'Line 1'}
        fields = {
            'key': 'example2026', 'quote': 'Example', 'quote_hash': 'sha256-n2:' + '0' * 64, 'justification': 'Example',
            'locator': {'page': 1}, 'doi': '10.12345/example', 'isbn': '978-0-00-000000-2',
            'url': 'https://example.org/', 'no_identifier_reason': 'Example',
            'zotero_link': 'zotero://select/library/items/ABCD1234',
            'found_via': {'route': 'other'}, 'analysis': {'report': artifact}, 'source_code': artifact,
        }
        for name, value in fields.items():
            with self.subTest(field=name):
                self.assertFalse(validator.is_valid({**self.inference_record(), name: value}))

    def test_inference_fields_rejected_elsewhere(self):
        validator = Draft202012Validator(SCHEMA)
        others = [RECORD, {**RECORD, 'evidence_type': 'reference'},
                  self.artifact_record('analysis_output'), self.artifact_record('source_code')]
        for record in others:
            validator.validate(record)
            self.assertFalse(validator.is_valid({k: v for k, v in record.items() if k != 'key'}))
            for changes in [{'inference_type': 'synthesis'}, {'argument': 'Example'},
                            {'argued_in': 'Discussion'}, {'retrieved_via': 'inference'}]:
                with self.subTest(evidence_type=record.get('evidence_type'), changes=changes):
                    self.assertFalse(validator.is_valid({**record, **changes}))
            if record.get('evidence_type') == 'analysis_output':
                validator.validate({**record, 'derived_from': []})
            else:
                self.assertFalse(validator.is_valid({**record, 'derived_from': ['R-0002']}))

    def test_argument_can_be_withheld(self):
        records = Draft202012Validator(SCHEMA)
        headers = Draft202012Validator({"$ref": "#/$defs/header", "$defs": SCHEMA["$defs"]})
        header = {'schema_version': '0.7.0', 'work': {'title': 'Example', 'type': 'manuscript'},
                  'level': 'full'}
        records.validate({**self.inference_record(), 'argument': 'withheld', 'private': ['argument']})
        headers.validate({**header, 'withheld': ['argument']})
        for name in ['argued_in', 'inference_type']:
            with self.subTest(name=name):
                self.assertFalse(records.is_valid({**self.inference_record(), 'private': [name]}))
                self.assertFalse(headers.is_valid({**header, 'withheld': [name]}))

    def test_field_reference_inference_examples(self):
        fields = (Path(__file__).resolve().parents[1] / 'docs/fields.md').read_text(encoding='utf-8')
        examples = [record for block in re.findall(r'```yaml\n(- .*?)```', fields, re.DOTALL)
                    for record in yaml.safe_load(block)]
        self.assertEqual([r['inference_type'] for r in examples], ['synthesis', 'position'])
        for record in examples:
            Draft202012Validator(SCHEMA).validate(record)

    def test_readme_examples(self):
        readme = (Path(__file__).resolve().parents[1] / 'README.md').read_text(encoding='utf-8')
        examples = re.findall(r'```yaml\n(.*?)```', readme, re.DOTALL)
        self.assertEqual(len(examples), 2)
        for example in examples:
            record = yaml.safe_load(example)[0]
            Draft202012Validator(SCHEMA).validate(record)
            normalized = unicodedata.normalize('NFKC', record['quote']).casefold()
            normalized = unicodedata.normalize('NFKC', normalized)
            normalized = ''.join(ch for ch in normalized if ch.isalnum())
            self.assertEqual(record['quote_hash'],
                             'sha256-n2:' + hashlib.sha256(normalized.encode('utf-8')).hexdigest())
            if record.get('evidence_type') == 'analysis_output':
                self.assertEqual(record['analysis']['report']['sha256'],
                                 hashlib.sha256(b'estimate = -0.25\n').hexdigest())
