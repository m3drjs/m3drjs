export interface User {
  id: number;
  email: string;
  full_name: string;
  is_active: boolean;
  is_superuser: boolean;
  preferences: { theme?: "dark" | "light"; enable_memory?: boolean; [k: string]: unknown };
  created_at: string;
}

export interface Citation {
  chunk_id: number;
  document_id?: number;
  document?: string;
  page: number | null;
  snippet: string;
  score?: number;
}

export interface ChatMessage {
  id: number;
  role: "user" | "assistant" | "system";
  content: string;
  tokens: number;
  meta: { citations?: Citation[]; model?: string; [k: string]: unknown };
  created_at: string;
}

export interface Conversation {
  id: number;
  title: string;
  model: string;
  system_prompt: string | null;
  is_archived: boolean;
  created_at: string;
  updated_at: string;
  message_count: number;
  messages?: ChatMessage[];
}

export interface DocumentItem {
  id: number;
  filename: string;
  original_name: string;
  content_type: string;
  size: number;
  status: "processing" | "ready" | "failed";
  error: string | null;
  page_count: number;
  char_count: number;
  summary: { summary?: string; key_points?: string[]; chunk_count?: number } & Partial<GenerationMeta>;
  created_at: string;
  updated_at: string;
  chunks?: { id: number; index: number; content: string; page_start: number | null; page_end: number | null }[];
}

export interface Note {
  id: number;
  title: string;
  body: string;
  category_id: number | null;
  category_name: string | null;
  is_favorite: boolean;
  tags: string[];
  created_at: string;
  updated_at: string;
}

export interface Category {
  id: number;
  name: string;
  color: string;
  created_at: string;
}

export type TaskStatus = "todo" | "in_progress" | "done";
export type Priority = "low" | "medium" | "high";

export interface Task {
  id: number;
  project_id: number | null;
  title: string;
  description: string;
  status: TaskStatus;
  priority: Priority;
  due_date: string | null;
  order: number;
  created_at: string;
  updated_at: string;
}

export interface Project {
  id: number;
  name: string;
  description: string;
  color: string;
  status: string;
  created_at: string;
  task_count: number;
}

export interface ProductivityReport {
  total_tasks: number;
  completed_tasks: number;
  in_progress_tasks: number;
  pending_tasks: number;
  completion_rate: number;
  by_priority: Record<string, number>;
  overdue_tasks: number;
  daily_created: { date: string; count: number }[];
  weekly_completed: { week: string; count: number }[];
}

export interface QuizQuestion {
  question: string;
  options: string[];
  answer_index: number;
  explanation: string;
}

export interface Quiz {
  id: number;
  title: string;
  document_id: number | null;
  questions: QuizQuestion[];
  meta?: GenerationMeta | null;
  created_at: string;
}

export interface Flashcard {
  id: number;
  document_id: number | null;
  front: string;
  back: string;
  last_reviewed: string | null;
  ease: number;
  meta?: GenerationMeta | null;
  created_at: string;
}

export interface StudyPlan {
  id: number;
  title: string;
  goal: string;
  schedule: { day: number; focus: string; minutes: number; tasks?: string[] }[];
  meta?: GenerationMeta | null;
  created_at: string;
}

export interface LearningProgress {
  total_flashcards: number;
  total_quizzes: number;
  total_study_plans: number;
  total_sessions: number;
  total_minutes: number;
  average_score: number;
}

export interface Dashboard {
  counts: {
    conversations: number;
    documents: number;
    notes: number;
    tasks_total: number;
    tasks_done: number;
    quizzes: number;
    flashcards: number;
  };
  task_completion_rate: number;
  recent_documents: { id: number; title: string; status: string }[];
  recent_conversations: { id: number; title: string }[];
  pending_tasks: { id: number; title: string; status: string; priority: Priority }[];
  productivity: ProductivityReport;
  learning: LearningProgress;
  insights: string[];
}

/** Who produced a piece of AI content: a real LLM or the built-in rule-based fallback. */
export interface GenerationMeta {
  generator: "llm" | "rules";
  provider: string;
  model: string;
}

export interface AiStatus {
  llm: { provider: string; model: string | null; generative: boolean; ok: boolean; error?: string };
  embeddings: {
    provider: string;
    model: string | null;
    dim: number;
    identity: string | null;
    ok: boolean;
    error?: string;
    index?: { vectors: number; stale: number; dim: number };
  };
}
