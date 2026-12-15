from unittest import TestCase
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
from dotenv import dotenv_values
from fastapi.testclient import TestClient
import httpx
import os
import setup_farm as setup
from . import history
from .main import app

URL='https://example.supabase.co'
PUB='sb_publishable_example'
SECRET='sb_secret_example'


class FarmSetup(TestCase):
    def test_keys(self):
        setup.validate(URL,PUB,SECRET)
        for args in [(URL,SECRET,PUB),(URL+'/other',PUB,SECRET),
                     ('https://example.supabase.co.other.test',PUB,SECRET)]:
            with self.assertRaises(ValueError):
                setup.validate(*args)
        self.assertEqual(history.db_headers(SECRET),dict(apikey=SECRET))
        self.assertEqual(history.db_headers('jwt')['Authorization'],'Bearer jwt')

    def test_config_and_save(self):
        with TemporaryDirectory() as tmp, patch.object(setup,'BACK',Path(tmp)/'server'), patch.object(setup,'WEB',Path(tmp)/'web'):
            setup.BACK.write_text('OTHER=keep\nENABLE_AUTH=false\n')
            with patch('sys.argv',['setup_farm.py']), patch('sys.stdin.isatty',return_value=True), patch('builtins.input',return_value=URL), patch('getpass.getpass',side_effect=[PUB,SECRET]), patch('httpx.Client.get') as read:
                read.side_effect=[httpx.Response(200,json={'external':{'phone':True}}),
                    httpx.Response(200),httpx.Response(401),httpx.Response(200),httpx.Response(403)]
                setup.main()
                self.assertTrue(all(x.kwargs['params']['limit']==0 for x in read.call_args_list[1:]))
            self.assertNotIn(SECRET,setup.WEB.read_text())
            self.assertEqual(dotenv_values(setup.BACK)['OTHER'],'keep')
            with patch.dict(os.environ,dotenv_values(setup.BACK)):
                self.assertTrue(TestClient(app).get('/api/config').json()['accounts'])

    def test_no_anonymous_grant(self):
        with patch('httpx.Client.get',side_effect=[httpx.Response(200,json={'external':{'phone':True}}),httpx.Response(200),httpx.Response(200)]):
            with self.assertRaisesRegex(ValueError,'anonymous'):
                setup.verify(URL,PUB,SECRET)

    def test_provider_disabled(self):
        with patch('httpx.Client.get',return_value=httpx.Response(200,json={'external':{'phone':False}})):
            with self.assertRaisesRegex(ValueError,'Enable Phone'):
                setup.verify(URL,PUB,SECRET)
