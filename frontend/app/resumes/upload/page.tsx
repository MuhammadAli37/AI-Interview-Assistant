"use client";
import { useRouter } from "next/navigation";
import AppShell from "@/components/AppShell";
import ResumeUploader from "@/components/ResumeUploader";
export default function UploadPage(){const router=useRouter();return <AppShell><p className="text-sm font-semibold text-brand">NEW RESUME</p><h1 className="mt-2 text-4xl font-bold">Upload a resume</h1><p className="mt-3 text-slate-500">We’ll extract the text before generating your review.</p><div className="mx-auto mt-10 max-w-2xl"><ResumeUploader onUploaded={r=>router.push(`/resumes/${r.id}/analysis`)}/></div></AppShell>}
