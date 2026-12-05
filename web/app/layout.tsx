import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "거울 던전 계산기",
  description: "림버스 컴퍼니 정가 및 동기화 자원 계산 플래너",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="ko"><body>{children}</body></html>;
}