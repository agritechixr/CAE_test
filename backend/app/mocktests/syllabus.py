"""Syllabus matching across exams, used to build tests from the whole question bank.

Every topic "covers" a set of reference-syllabus topics (the GATE/ICAR subjects in
app/seed/crosswalk.py):
  * a reference topic covers itself and its subtopics;
  * another exam's topic covers what the crosswalk links it (or its subtopics) to;
  * another exam's subtopic without links of its own covers what its parent covers.

A question fits a test target (a set of topics) when its topic is one of the target topics or
their subtopics, or when everything its topic covers lies inside what the target covers.
Topics with no links (e.g. Workshop Technology) stay with their own exam.
"""
from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Subject, Topic, TopicLink
from app.seed.crosswalk import REFERENCE_SUBJECTS


class Syllabus:
    def __init__(self, db: Session):
        self.subject_of: dict[int, int] = {}
        self.parent_of: dict[int, int | None] = {}
        self.children: dict[int, list[int]] = defaultdict(list)
        self.roots_of_subject: dict[int, list[int]] = defaultdict(list)
        for t_id, s_id, parent in db.execute(select(Topic.id, Topic.subject_id, Topic.parent_id)):
            self.subject_of[t_id] = s_id
            self.parent_of[t_id] = parent
            if parent is None:
                self.roots_of_subject[s_id].append(t_id)
            else:
                self.children[parent].append(t_id)
        self.reference_subjects = set(db.scalars(select(Subject.id).where(Subject.code.in_(REFERENCE_SUBJECTS))))
        self.links: dict[int, set[int]] = defaultdict(set)
        for a, b in db.execute(select(TopicLink.topic_id, TopicLink.linked_topic_id)):
            self.links[a].add(b)
        self._coverage: dict[int, frozenset[int]] = {}

    def expand(self, topic_id: int) -> set[int]:
        """The topic and its subtopics."""
        return {topic_id, *self.children.get(topic_id, ())}

    def coverage(self, topic_id: int) -> frozenset[int]:
        if topic_id in self._coverage:
            return self._coverage[topic_id]
        if topic_id not in self.subject_of:
            result: set[int] = set()
        elif self.subject_of[topic_id] in self.reference_subjects:
            result = self.expand(topic_id)
        else:
            result = set()
            for t in self.expand(topic_id):
                for linked in self.links.get(t, ()):
                    result |= self.expand(linked)
            parent = self.parent_of.get(topic_id)
            if not result and parent is not None:
                result = set(self.coverage(parent))
        self._coverage[topic_id] = frozenset(result)
        return self._coverage[topic_id]

    def target(self, topic_ids: list[int]) -> "Target":
        return Target(self, topic_ids)

    def subject_target(self, subject_ids: list[int]) -> "Target":
        return Target(self, [t for s in subject_ids for t in self.roots_of_subject.get(s, [])], set(subject_ids))


class Target:
    """What a test (or one section of it) asks for: some topics, and whole subjects for subject tests."""

    def __init__(self, syllabus: Syllabus, topic_ids: list[int], subject_ids: set[int] | None = None):
        self.syllabus = syllabus
        self.subject_ids = subject_ids or set()
        # Each accepted question is filed under one of these groups, so picks can be spread across them.
        self.group_of: dict[int, int] = {}
        self.covered: dict[int, int] = {}
        for root in topic_ids:
            for t in syllabus.expand(root):
                self.group_of.setdefault(t, root)
            for c in syllabus.coverage(root):
                self.covered.setdefault(c, root)

    def group(self, topic_id: int | None, subject_id: int) -> int | None:
        """The target group a question belongs to, or None if it does not fit this target."""
        if topic_id is None:
            return -subject_id if subject_id in self.subject_ids else None
        if topic_id in self.group_of:
            return self.group_of[topic_id]
        cover = self.syllabus.coverage(topic_id)
        if not cover or any(c not in self.covered for c in cover):
            return None
        # File it under the target topic that covers most of it.
        votes: dict[int, int] = defaultdict(int)
        for c in cover:
            votes[self.covered[c]] += 1
        return max(sorted(votes), key=votes.__getitem__)
