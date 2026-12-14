import type { Metadata } from "next";
import "@fontsource-variable/manrope";
import "@fontsource-variable/newsreader/opsz.css";
import "@/styles/globals.css";
import { ToastProvider } from "@/lib/hooks";
import { WakeGate } from "@/components/wake";

export const metadata: Metadata = {
  title: "Campus OS",
  description: "One platform for students, professors and administrators: academics, careers, fees and AI guidance.",
};

const themeInit = `try{var t=localStorage.getItem('cos-theme');if(!t){t=window.matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light'}document.documentElement.dataset.theme=t}catch(e){}`;

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en-IN" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: themeInit }} />
      </head>
      <body>
        <a href="#main" className="sr-only">Skip to content</a>
        <ToastProvider>{children}</ToastProvider>
        <WakeGate />
      </body>
    </html>
  );
}
