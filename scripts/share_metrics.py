"""Deterministic candidates from deduplicated visible user turns, never hidden reasoning."""
from collections import Counter
from datetime import date
import re

WORDS=re.compile(r"[^\W\d_]+(?:[-’'][^\W\d_]+)*|\d+",re.UNICODE)
# Explicit cue match, not a judgment of whether a response failed.
REWORK=re.compile(r'(?im)^\s*(?:переделай|перепиши|исправь|попробуй\s+ещ[её]\s+раз|сделай\s+заново|redo|rewrite|try\s+again|fix\s+(?:this|it|that))\b')
class Metrics:
    def __init__(self):
        self.turns=[]; self.sessions=Counter(); self.days=Counter(); self.sources=Counter(); self.longest=0; self.total_words=0; self.single=0; self.rework=0
    def add(self,source,session,stamp,text):
        n=len(WORDS.findall(text)); self.turns.append((stamp,source)); self.sessions[(source,session)]+=1; self.days[stamp.date()]+=1; self.sources[source]+=1
        self.longest=max(self.longest,n); self.total_words+=n; self.single+=n==1; self.rework+=bool(REWORK.search(text))
    def result(self):
        n=len(self.turns)
        if not n:return {}
        streak=best=0; prev=None
        for day in sorted(self.days):
            streak=streak+1 if prev and (day-prev).days==1 else 1;best=max(best,streak);prev=day
        # Group simultaneous events; skip ambiguous source groups instead of inventing an order.
        groups={}
        for t,s in self.turns: groups.setdefault(t,set()).add(s)
        switches=0; prev=None
        for t,ss in sorted(groups.items()):
            if len(ss)!=1: prev=None;continue
            s=next(iter(ss))
            if prev and s!=prev[1] and 0<(t-prev[0]).total_seconds()<=900:switches+=1
            prev=(t,s)
        # Arbitrary export source names are not automatically publishable.
        top,count=sorted(self.sources.items(),key=lambda kv:(-kv[1],kv[0]))[0]
        d={'prompts':n,'sessions':len(self.sessions),'active_days':len(self.days),'streak_days':best,'longest_session_prompts':max(self.sessions.values()),'total_prompt_words':self.total_words,'average_prompt_words':round(self.total_words/n,1),'longest_prompt_words':self.longest,'one_word_prompts':self.single,'rework_cue_prompts':self.rework,'busiest_day_prompts':max(self.days.values()),'sources_count':len(self.sources)}
        if len(self.sources)>1:d['quick_source_switches']=switches
        if top in ('claude','codex','antigravity','chatgpt','gemini','claude-code','antigravity-cli','antigravity-ide'):
            d['top_source']={'claude':'Claude Code','claude-code':'Claude Code','codex':'Codex','antigravity':'Antigravity','antigravity-cli':'Antigravity CLI','antigravity-ide':'Antigravity IDE','chatgpt':'ChatGPT','gemini':'Gemini'}[top]
        return d
