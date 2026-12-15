import os
from unittest import TestCase
from unittest.mock import patch
from fastapi.testclient import TestClient
from .main import app
from . import assistant as a

class AssistantTests(TestCase):
    def test_directory(self):
        rows = a.directory(a.CSV)
        self.assertEqual(len(rows),74)
        self.assertTrue(all(r['address'] and r['email'] and r['phones'] for r in rows.values()))
        self.assertEqual(len(rows['Hoskote APMC']['phones']),2)
        self.assertEqual(len(rows['Hirekerur APMC']['phones']),1)
        self.assertEqual(rows['Athani APMC']['phones'][0]['dial'],'08289251154')

    def test_contact_scope(self):
        data = dict(analytical_result=dict(best_selling_option=dict(mandi_name='Hoskote APMC'),
            ranked_selling_options=[dict(mandi_name='Athani APMC'),dict(mandi_name='Missing')]))
        self.assertEqual(set(a.enrich(data)),{'Hoskote APMC','Athani APMC'})
        with patch.object(a,'directory',side_effect=OSError):
            self.assertEqual(a.enrich(data),{})

    @patch.dict(os.environ,GEMINI_API_KEY='test',GEMINI_MODEL='test')
    def test_chat(self):
        client = TestClient(app,headers={'X-Session':'c'*64})
        for value,expected in [('risk','risk'),('pay 8000',None),(TimeoutError(),None)]:
            a.recent.clear()
            with patch.object(a,'classify',return_value=value,side_effect=value if isinstance(value,Exception) else None):
                r=client.post('/api/ask',json={'question':'ಅಪಾಯ ಎಷ್ಟು?', 'previous':'why'})
                self.assertEqual(r.json(),{'topic':expected})
        self.assertEqual(client.post('/api/ask',json={'question':'x'*301}).status_code,422)

    @patch.dict(os.environ,GEMINI_API_KEY='')
    def test_local(self):
        with patch.object(a,'classify') as fn:
            self.assertIsNone(a.ask(a.Ask(question='risk'),'x')['topic'])
            fn.assert_not_called()
