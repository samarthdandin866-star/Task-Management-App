import unittest, tempfile, threading, http.cookiejar, urllib.request, urllib.error
from pathlib import Path
from urllib.parse import urlencode
import server
from common import database,today,ValidationError
from datetime import date,timedelta

class HttpTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/'test.db'
        self.httpd=server.create_server(server.ROOT,server.route,server.initialize,0,self.path)
        self.thread=threading.Thread(target=self.httpd.serve_forever,daemon=True);self.thread.start()
        self.url='http://127.0.0.1:'+str(self.httpd.server_port)
        self.client=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    def tearDown(self):
        self.httpd.shutdown();self.httpd.server_close();self.thread.join();self.tmp.cleanup()
    def get(self,path='/',client=None):
        with (client or self.client).open(self.url+path) as response:
            self.assertEqual(response.status,200);return response.read().decode()
    def post(self,path,data,client=None):
        req=urllib.request.Request(self.url+path,data=urlencode(data).encode(),headers={'Content-Type':'application/x-www-form-urlencoded'})
        with (client or self.client).open(req) as response:
            self.assertEqual(response.status,200);return response.read().decode()

class TaskTests(HttpTest):
    def test_initial_dashboard(self):
        self.assertIn('Revise database normalization',self.get())
        self.assertIn('Total tasks',self.get())
    def test_create_edit_delete(self):
        self.assertIn('Task added.',self.post('/tasks/add',{'title':'Test task','description':'Study server code','priority':'High','status':'Pending','due_date':today()}))
        self.assertIn('Test task',self.get('/?q=Test+task'))
        with database(self.path) as db:tid=db.execute("SELECT id FROM tasks WHERE title='Test task'").fetchone()[0]
        self.assertIn('Task updated.',self.post('/tasks/edit',{'id':tid,'title':'Edited task','description':'Revised','priority':'Low','status':'In progress','due_date':''}))
        self.assertIn('Edited task',self.get('/?status=In+progress'))
        self.assertIn('Task deleted.',self.post('/tasks/delete',{'id':tid}))
        self.assertNotIn('Edited task',self.get())
    def test_toggle_status(self):
        self.assertIn('Task status updated.',self.post('/tasks/toggle',{'id':1}))
        self.assertIn('Revise database normalization',self.get('/?status=Completed'))
        self.post('/tasks/toggle',{'id':1})
        self.assertNotIn('Revise database normalization',self.get('/?status=Completed'))
    def test_validation_and_filters(self):
        self.assertIn('Task title is required.',self.post('/tasks/add',{'title':'','priority':'High','status':'Pending'}))
        self.assertIn('Invalid priority',self.post('/tasks/add',{'title':'X','priority':'fake','status':'Pending'}))
        self.assertIn('valid date',self.post('/tasks/add',{'title':'X','priority':'High','status':'Pending','due_date':'invalid'}))
        self.assertIn('No matching tasks',self.get('/?q=not-a-task'))
    def test_browser_origin_policy(self):
        # Browsers send their origin for normal same-origin navigation form POSTs
        # with Referrer-Policy: same-origin; the old no-referrer header sent null.
        with self.client.open(self.url+'/') as response:
            self.assertEqual(response.headers.get('Referrer-Policy'),'same-origin')
            self.assertIn('portfolio_session_'+str(self.httpd.server_port)+'=',response.headers.get('Set-Cookie',''))
        for asset,ctype in [('/static/style.css','text/css'),('/static/app.js','application/javascript')]:
            with self.client.open(self.url+asset) as response:
                self.assertEqual(response.headers.get_content_type(),ctype)
        body=urlencode({'id':1}).encode()
        for origin,site in [('null','same-origin'),('https://example.invalid','cross-site'),(self.url,'same-site')]:
            request=urllib.request.Request(self.url+'/tasks/toggle',data=body,headers={'Content-Type':'application/x-www-form-urlencoded','Origin':origin,'Sec-Fetch-Site':site})
            with self.assertRaises(urllib.error.HTTPError) as error:
                self.client.open(request)
            self.assertEqual(error.exception.code,403)
        request=urllib.request.Request(self.url+'/tasks/toggle',data=body,headers={'Content-Type':'application/x-www-form-urlencoded','Origin':self.url,'Sec-Fetch-Site':'same-origin'})
        with self.client.open(request) as response:
            self.assertEqual(response.status,200)
            self.assertIn('Task status updated.',response.read().decode())
if __name__=='__main__':unittest.main()
