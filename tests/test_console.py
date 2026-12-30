import importlib.util
import os
import shutil
import socket
import subprocess
import sys
import time
import unittest
from pathlib import Path

from tests import test_reviews
from pm.console import Coordinator


class Console(unittest.TestCase):
    cli = test_reviews.Reviews.cli
    git = test_reviews.Reviews.git
    document = test_reviews.Reviews.document
    submit = test_reviews.Reviews.submit

    def setUp(self):
        test_reviews.Reviews.setUp(self)
        self.submit()
        self.secret = (self.tmp/"ann").read_text()

    def test_session(self):
        service=Coordinator(self.repo)
        session=service.request("session",{"key":self.secret},"","")
        auth=session["cookie"],session["csrf"]
        route="reviews/RV-1"
        review=service.request(route,None,*auth)
        payload=dict(action="comment",data=dict(text="Recheck"),version=len(review["events"]),
                     sha256=review["sha256"])
        with self.assertRaises(PermissionError):
            service.request(route+"/comments",payload,auth[0],"wrong")
        service.request(route+"/comments",payload,*auth)
        with self.assertRaises(ValueError):
            service.request(route+"/comments",payload,*auth)
        self.assertEqual(len(self.cli("reviews","show","RV-1")["result"]["comments"]),1)
        self.cli("rotate","ann",self.tmp/"new",actor="owner")
        with self.assertRaises(PermissionError):
            service.request("project",None,*auth)

    @unittest.skipUnless(importlib.util.find_spec("fastapi"),"optional FastAPI")
    def test_origin(self):
        from fastapi.testclient import TestClient
        from pm.console import application
        host="http://127.0.0.1:8765"
        client=TestClient(application(self.repo,8765),base_url=host)
        payload={"key":self.secret}
        url="/api/v1/session"
        self.assertEqual(client.get("/api/v1/project").status_code,403)
        self.assertEqual(client.post(url,json=payload,headers={"origin":"https://example.org"}).status_code,403)
        response=client.post(url,json=payload,headers={"origin":host})
        self.assertEqual(response.status_code,200)
        self.assertNotIn(self.secret,response.text)
        headers={"x-review-token":response.json()["csrf"]}
        self.assertEqual(client.get("/api/v1/reviews",headers=headers).status_code,200)

    @unittest.skipUnless(os.getenv("IF_BROWSER"),"set IF_BROWSER for Playwright")
    def test_browser(self):
        from playwright.sync_api import sync_playwright
        with socket.socket() as sock:
            sock.bind(("127.0.0.1",0))
            port=sock.getsockname()[1]
        cli=Path(__file__).resolve().parents[1]/"infrafrontier"
        server=subprocess.Popen([sys.executable,str(cli),"--root",str(self.repo),"serve","--port",str(port)])
        try:
            for _ in range(100):
                try:
                    socket.create_connection(("127.0.0.1",port),timeout=1).close()
                    break
                except OSError:
                    time.sleep(.1)
            with sync_playwright() as pw:
                browser=pw.chromium.launch(executable_path=shutil.which(os.environ["IF_BROWSER"]))
                for who in ("ann","bob"):
                    page=browser.new_page()
                    page.set_default_timeout(8000)
                    page.goto(f"http://127.0.0.1:{port}/")
                    page.fill("#key",(self.tmp/who).read_text())
                    page.click("#login button")
                    page.click("#list button")
                    page.click("text=Diff")
                    if who=="ann":
                        page.fill("textarea","Looks good")
                        page.get_by_role("button",name="Comment",exact=True).click()
                        page.wait_for_selector("text=Looks good")
                    page.on("dialog",lambda d:d.accept())
                    page.click("text=Approve revision 1")
                    page.wait_for_selector("text=Approved: ann" if who=="ann" else "text=Approved: ann, bob")
                    page.click("#logout")
                    page.wait_for_selector("#login")
                browser.close()
            self.assertEqual(self.cli("reviews","show","RV-1")["result"]["status"],"approved")
        finally:
            server.terminate()
            server.wait(timeout=10)
