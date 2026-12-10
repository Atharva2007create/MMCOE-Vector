import type { Metadata } from "next";
import type { ReactNode } from "react";
import "./globals.css";
import "./admissions.css";

export const metadata: Metadata = { title: "MMCOE Vector" };

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
