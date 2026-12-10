import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "AI StudyMate — Learn with clarity",
  description: "Your AI-powered workspace for focused, effective learning."
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
