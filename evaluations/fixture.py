"""Offline model responses for both API dialects."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

def messages(first, target, code):
    usage = dict(input_tokens=10, output_tokens=1)
    events = [dict(type="message_start", message=dict(type="message", id="msg1", role="assistant", model="deepseek-v4-flash", content=[], usage=usage, stop_reason=None))]
    if first:
        block = dict(type="tool_use", id="write1", name="write", input={})
        delta = dict(type="input_json_delta", partial_json=json.dumps(dict(file_path=target, content=code)))
    else:
        block = dict(type="text", text="")
        delta = dict(type="text_delta", text="Done")
    events.extend([dict(type="content_block_start", index=0, content_block=block),
                   dict(type="content_block_delta", index=0, delta=delta),
                   dict(type="content_block_stop", index=0),
                   dict(type="message_delta", delta=dict(stop_reason="tool_use" if first else "end_turn",stop_sequence=None),usage=usage),
                   dict(type="message_stop")])
    return "".join("event: "+e["type"]+"\ndata: "+json.dumps(e)+"\n\n" for e in events).encode()


class Endpoint(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        history = body.get("messages",[])
        if self.path == "/v1/responses":
            first = not any(msg.get("call_id") == "call1" for msg in body["input"])
            content = responses(first,self.server.target,self.server.code)
            mime = "text/event-stream"
        elif self.path == "/v1/messages":
            content = messages("tool_result" not in str(history), self.server.target, self.server.code)
            mime = "text/event-stream"
        elif self.path == "/chat/completions":
            first = history[-1]["role"] == "user"
            msg = dict(role="assistant", content="Done")
            if first:
                target = self.server.target
                if getattr(self.server,"route_by_task",False) and "src/other.py" in history[0]["content"]:
                    target = "src/other.py"
                args = dict(path=target, old="", new=self.server.code)
                if len(history)>1 and getattr(self.server,"replacement",None):
                    args.update(old=self.server.code,new=self.server.replacement)
                fn = dict(name="apply_patch", arguments=json.dumps(args))
                msg.update(tool_calls=[dict(type="function",id="write1",function=fn)])
            choice = dict(message=msg,finish_reason="tool_calls" if first else "stop")
            content = json.dumps(dict(choices=[choice],usage=dict(total_tokens=11))).encode()
            if getattr(self.server,"invalid",False):
                content = b"broken"
            mime = "application/json"
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type",mime)
        self.end_headers()
        self.wfile.write(content)


def responses(first, target, code):
    item = (dict(type="function_call",id="ctc_1",call_id="call1",name="exec_command",arguments=json.dumps(dict(cmd="mkdir -p src && cat > "+target+" <<'END'\n"+code.rstrip()+"\nEND")),status="completed") if first
            else dict(type="message",role="assistant",id="msg_1",status="completed",content=[dict(type="output_text",text="Done",annotations=[])]))
    events = [dict(type="response.created",response=dict(id="resp_1",status="in_progress")),
              dict(type="response.output_item.done",output_index=0,item=item),
              dict(type="response.completed",response=dict(id="resp_1",status="completed",output=[item],
                    usage=dict(input_tokens=10,output_tokens=1,total_tokens=11)))]
    return "".join("event: "+e["type"]+"\ndata: "+json.dumps(e)+"\n\n" for e in events).encode()
