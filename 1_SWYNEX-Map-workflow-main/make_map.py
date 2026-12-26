"""Draws workflow-map.png. Needs Graphviz installed. Run: python make_map.py"""
import subprocess
dot = r'''digraph G { dpi=160; labelloc=t; fontsize=20; fontname="Helvetica-Bold";
 label="Swynex Lead Automation Workflow Prototype\nUnofficial concept, synthetic data\n ";
 node [shape=box, style="rounded,filled", fillcolor="#eef4ff", fontname="Helvetica"]; edge [fontname="Helvetica"];
 in [label="Swynex lead event\nevent_id, lead_id, segment, status, attempt"];
 d [shape=diamond, label="event_id already processed?"];
 v [shape=diamond, label="All fields valid?"];
 c [shape=diamond, label="status = closed?"]; a [shape=diamond, label="attempt = 3?"]; s [shape=diamond, label="status?"];
 q [label="QUARANTINE\nSwynex Human Review Queue", fillcolor="#fde2e2"];
 x [label="CLOSED\nNo owner (archive)"];
 e [label="ESCALATED\nSwynex Sales Manager", fillcolor="#fff0d6"];
 as [label="ASSIGNED\nowner by segment"]; r [label="RETRY\nowner by segment"];
 o [shape=note, label="Owner by segment\nEnterprise: Swynex Senior Account Executive\nMid-market: Swynex Mid-Market Sales Team\nSmall business: Swynex SMB Team"];
 in->d; d->q [label="yes"]; d->v [label="no"]; v->q [label="no"]; v->c [label="yes"];
 c->x [label="yes"]; c->a [label="no"]; a->e [label="yes"]; a->s [label="no"];
 s->as [label="open"]; s->r [label="pending"]; as->o [style=dashed]; r->o [style=dashed]; }'''
subprocess.run(["dot", "-Tpng", "-o", "workflow-map.png"], input=dot, text=True, check=True)
