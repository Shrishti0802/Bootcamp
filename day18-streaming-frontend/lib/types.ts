export type Citation = { file: string; page: number };

export type StreamEvent =
  | { type: "token"; text: string }
  | ({ type: "citation" } & Citation)
  | { type: "done" };

export type Message = {
  id: string;
  question: string;
  answer: string;
  citations: Citation[];
  status: "loading" | "streaming" | "done" | "error";
  error?: string;
};