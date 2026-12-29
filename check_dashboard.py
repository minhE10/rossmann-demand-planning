"""Verify the six Streamlit views via a frontend session."""
import sys
from websockets.sync.client import connect
from streamlit.proto.BackMsg_pb2 import BackMsg
from streamlit.proto.ForwardMsg_pb2 import ForwardMsg


def verify(url):
    with connect(url.replace('http','ws',1)+'/_stcore/stream', origin=url,
                 subprotocols=['streamlit'],open_timeout=90, max_size=16*1024*1024) as sock:
        selector = None
        for index in range(6):
            req = BackMsg()
            req.rerun_script.SetInParent()
            if index:
                radio = req.rerun_script.widget_states.widgets.add()
                radio.id = selector
                radio.string_value = options[index]
            sock.send(req.SerializeToString())
            metrics, titles, tables = [], [], 0
            for _ in range(500):
                msg = ForwardMsg.FromString(sock.recv(timeout=90))
                if msg.HasField('script_finished'):
                    break
                if not msg.HasField('delta'):
                    continue
                element = msg.delta.new_element
                kind = element.WhichOneof('type')
                if kind == 'exception':
                    raise RuntimeError(str(element.exception)[:2000])
                if kind == 'radio' and len(element.radio.options)==6:
                    selector = element.radio.id
                    options = list(element.radio.options)
                if kind == 'heading':
                    titles.append(element.heading.body)
                if kind == 'metric':
                    metrics.append(element.metric.body)
                tables += int(kind=='dataframe')
            print(index,titles[:3],metrics[:4],tables,flush=True)
            if not selector or not titles or (index!=2 and len(metrics)<4) or (index==2 and tables<2):
                raise RuntimeError('Dashboard view did not finish rendering')


if __name__=='__main__':
    verify(sys.argv[1].rstrip('/'))
