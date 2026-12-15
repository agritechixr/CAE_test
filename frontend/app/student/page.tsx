"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { auth, type MyExams } from "@/lib/auth";
import { useRequireUser } from "@/lib/useUser";

export default function StudentDashboard() {
  const { user } = useRequireUser();
  const [exams, setExams] = useState<MyExams | null>(null);

  useEffect(() => {
    if (user) auth.myExams().then(setExams).catch(() => setExams({ primary_exam: null, examinations: [] }));
  }, [user]);

  if (!user || !exams) return <p className="muted">Loading…</p>;
  const primary = exams.examinations.find((e) => e.code === exams.primary_exam);
  const others = exams.examinations.filter((e) => e.code !== exams.primary_exam);
  const unverified = [!user.email_verified && "email", !user.phone_verified && "mobile number"].filter(Boolean);

  return (
    <>
      <h1>Welcome, {user.name.split(" ")[0]}</h1>
      {unverified.length > 0 && (
        <div className="notice">
          Your {unverified.join(" and ")} {unverified.length > 1 ? "are" : "is"} not verified yet.{" "}
          <Link href="/student/profile">Verify now</Link>
        </div>
      )}

      <h2>Your examinations</h2>
      {exams.examinations.length === 0 ? (
        <div className="card">
          <p>Choose the examinations you are preparing for to personalise your dashboard.</p>
          <Link href="/student/exams" className="button">Choose examinations</Link>
        </div>
      ) : (
        <>
          <div className="grid">
            {primary && (
              <div className="card primary">
                <span className="badge">Main exam</span>
                <h3>{primary.short_name}</h3>
                <div className="muted">{primary.name}</div>
                <p><Link href={`/exams/${primary.code}`}>Pattern and syllabus →</Link></p>
              </div>
            )}
            {others.map((e) => (
              <div className="card" key={e.code}>
                <h3>{e.short_name}</h3>
                <div className="muted">{e.name}</div>
                <p><Link href={`/exams/${e.code}`}>Pattern and syllabus →</Link></p>
              </div>
            ))}
          </div>
          <p><Link href="/student/exams">Change examinations</Link></p>
        </>
      )}

      <h2>Mock tests</h2>
      <div className="card">
        <p className="muted">
          Mock tests and results for your examinations will appear here once the test engine is ready.
        </p>
      </div>

      <h2>Account</h2>
      <div className="card">
        <p>{user.email} · {user.phone}</p>
        <Link href="/student/profile">Edit profile and password</Link>
      </div>
    </>
  );
}
