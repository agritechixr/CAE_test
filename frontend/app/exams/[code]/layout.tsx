import { UnfinishedBanner } from "@/components/UnfinishedTests";

/** Every page of one exam: a signed-in student's unfinished tests of that exam come first. */
export default async function ExamLayout({ children, params }: { children: React.ReactNode; params: Promise<{ code: string }> }) {
  const { code } = await params;
  return (
    <>
      <UnfinishedBanner exam={decodeURIComponent(code)} />
      {children}
    </>
  );
}
