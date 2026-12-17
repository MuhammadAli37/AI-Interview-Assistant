import "./globals.css";
import type { Metadata } from "next";
export const metadata: Metadata = { title:"AI Interview Assistant", description:"Your focused workspace for interview preparation." };
export default function RootLayout({children}:{children:React.ReactNode}){return <html lang="en"><body>{children}</body></html>}
