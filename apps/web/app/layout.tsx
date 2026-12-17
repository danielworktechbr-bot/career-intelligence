import "./globals.css";
export const metadata = { title: "Career Intelligence", description: "Inteligência profissional e gestão de candidaturas" };
export default function RootLayout({ children }: { children: React.ReactNode }) {
  return <html lang="pt-BR"><body>{children}</body></html>;
}
