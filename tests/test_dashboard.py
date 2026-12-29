"""Offline project controls and lease-bound request validation."""
import json
import os
from pathlib import Path
import subprocess
import unittest
from tests import test_engineering


class Dashboard(unittest.TestCase):
    cli = test_engineering.Managed.cli
    git = test_engineering.Managed.git
    setUp = test_engineering.Managed.setUp
    start = test_engineering.Managed.start

    def test_metrics(self):
        note = self.tmp/"guidance"
        note.write_text("private guidance text")
        self.cli("guidance","FR-01","1",note,actor="owner")
        self.start()
        before = self.cli("status")["version"]
        view = self.cli("dashboard")
        self.assertEqual(view["performance"],self.cli("performance"))
        self.assertEqual(view["operations"]["active_leases"],1)
        self.assertEqual(view["version"],before)
        html = (self.repo/".project/reports/index.html").read_text()
        self.assertNotIn(note.read_text(),html)
        self.assertNotIn((self.tmp/"owner").read_text().strip(),html)
        self.assertNotIn("__CONTROLS__",html)
        self.assertIn("Runtime comparison",html)

    def test_recover_and_restore(self):
        folder,lease = self.start()
        (folder/"src").mkdir()
        (folder/"src/copy.py").write_text("draft=1")
        path = self.tmp/"recovery.json"
        def prepare():
            request = self.cli("dashboard")["recovery"]["T01"]
            return dict(request,note="Stopped and inspected",confirmed=True)
        old = prepare()
        path.write_text(json.dumps(old))
        self.cli("apply-recovery",path,fail=True)
        saved = self.cli("checkpoint","T01",lease,"before failure","snapshot")["result"]["snapshot"]
        self.assertIn("Stale",self.cli("apply-recovery",path,actor="owner",fail=True))
        request = prepare()
        for bad in (dict(request,lease="wrong"),dict(request,confirmed=False),
                    dict(request,action="release"),dict(request,note=" ")):
            path.write_text(json.dumps(bad))
            self.cli("apply-recovery",path,actor="owner",fail=True)
        path.write_text(json.dumps(request))
        result = self.cli("apply-recovery",path,actor="owner")
        self.assertEqual(result["tasks"]["T01"]["state"],"Paused")
        self.cli("apply-recovery",path,actor="owner",fail=True)
        restore = prepare()
        self.assertEqual(restore["snapshot"],saved["sha256"])
        path.write_text(json.dumps(dict(restore,snapshot="tampered")))
        self.cli("apply-recovery",path,actor="owner",fail=True)
        path.write_text(json.dumps(restore))
        self.cli("apply-recovery",path,actor="owner")
        self.assertFalse(self.cli("dashboard")["recovery"])
        fresh,_ = self.start()
        self.assertEqual((fresh/"src/copy.py").read_text(),"draft=1")

    @unittest.skipUnless(os.environ.get("IF_BROWSER"),"set IF_BROWSER to a Chrome executable")
    def test_browser(self):
        self.start()
        self.cli("dashboard")
        managed = self.repo/".project/reports/index.html"
        pilot = test_engineering.BASE/"examples/transfer/reports/index.html"
        for page,width in ((managed,390),(pilot,1360)):
            html = page.read_text()
            script = """
            function check(value){if(!value)throw Error('Unexpected dashboard state')}
            for(const name of Object.keys(views))show(name);
            show('Dependencies');
            check(document.querySelectorAll('.node').length===tasks.length);
            $('fit').click();
            check($('canvas').parentElement.scrollWidth<=$('canvas').parentElement.clientWidth+1);
            document.querySelector('.node').click();
            check($('inspector').textContent.includes('Direct dependents'));
            $('critical').click();
            if(p.trace){
              show('Performance');
              for(const key in units){
                $('metric').value=key;
                $('metric').onchange();
                check(document.querySelectorAll('.bar').length===1);
              }
              show('Recovery');
              const form=document.querySelector('#cases form');
              form.querySelector('textarea').value='Reviewed <test>';
              form.querySelector('input').click();
              form.requestSubmit();
              const href=form.querySelector('a').href;
              const data=JSON.parse(decodeURIComponent(href.split(',')[1]));
              check(data.note==='Reviewed <test>'&&data.lease===p.tasks.T01.lease.id);
              check(!form.querySelector('test'));
              form.querySelector('input').click();
              check(!form.querySelector('a'));
            }else{
              check(document.querySelectorAll('#canvas g path').length>0);
            }
            check(document.documentElement.scrollWidth<=innerWidth);
            document.title='Browser controls verified';
            """
            file = self.tmp/"check.html"
            file.write_text(html.replace("</script></html>",script+"</script></html>"))
            proc = subprocess.run([os.environ["IF_BROWSER"],"--headless","--disable-gpu",
                "--disable-background-networking","--disable-extensions","--no-first-run",
                "--user-data-dir="+str(self.tmp/"browser"),f"--window-size={width},860",
                "--dump-dom",file.resolve().as_uri()],text=True,capture_output=True,timeout=40)
            self.assertEqual(proc.returncode,0,proc.stderr[-500:])
            self.assertIn("<title>Browser controls verified</title>",proc.stdout[:500],
                          proc.stdout[:300]+proc.stderr[-350:])
