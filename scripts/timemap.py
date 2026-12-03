"""Map source timecodes through a cut (segments json) and a silence-removal timemap to final output times."""
import json, bisect
class Mapper:
    def __init__(self, segments_json, timemap_json=None):
        k=json.load(open(segments_json))['keep']
        self.a=[(s['src_start'],s['src_end'],s['out_start']) for s in k]
        self.b=None
        if timemap_json:
            t=json.load(open(timemap_json))['kept']
            self.b=[(s['source_start'],s['source_end'],s['output_start']) for s in t]
    @staticmethod
    def _map(table,t):
        for s,e,o in table:
            if t<s: return o            # inside a removed region: snap to next kept start
            if t<e: return o+(t-s)
        s,e,o=table[-1]; return o+(e-s)
    def __call__(self,t):
        v1=self._map(self.a,t)
        return self._map(self.b,v1) if self.b else v1
