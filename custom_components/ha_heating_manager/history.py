"""Bounded local preview history, independent of physical actuation."""
from datetime import timedelta

class PreviewHistory:
    def __init__(self):
        self.samples = {}
    def record(self, now, results):
        cutoff = now - timedelta(days=7)
        for rid in list(self.samples):
            if rid not in results:
                del self.samples[rid]
        for rid, result in results.items():
            series = self.samples.setdefault(rid, [])
            series[:] = [p for p in series if p[0] >= cutoff]
            if not series or now - series[-1][0] >= timedelta(minutes=5):
                series.append((now, result.get("actual_temperature"), result.get("temperature")))
            series[:] = series[-2017:]
    def export(self, rid):
        return [{"time":t.isoformat(),"actual":a,"target":s} for t,a,s in self.samples.get(rid, [])]
