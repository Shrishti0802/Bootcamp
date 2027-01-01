import "./globals.css";

export const metadata = {
  title: "Manuals Chat",
  description: "Ask questions about the equipment manuals and policy documents",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}