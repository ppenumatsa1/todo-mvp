// Kept in sync with contracts/types.ts; the web image can be built from apps/web.
export type Priority = "low" | "normal" | "high";
export type TaskView = "all" | "inbox" | "today" | "upcoming" | "history";
export interface UserOption {
  id: string;
  name: string;
}
export interface UserContext {
  is_admin: boolean;
  users: UserOption[];
}
export interface Project {
  id: string;
  owner_id: string;
  name: string;
  archived: boolean;
  created_at: string;
  updated_at: string;
}
export interface Task {
  id: string;
  owner_id: string;
  project_id: string | null;
  title: string;
  description: string | null;
  due_date: string | null;
  due_at: string | null;
  priority: Priority;
  labels: string[];
  reminder_at: string | null;
  completed: boolean;
  completed_at: string | null;
  created_at: string;
  updated_at: string;
}
export type TaskInput = Pick<Task, "title"> &
  Partial<
    Pick<
      Task,
      | "project_id"
      | "description"
      | "due_date"
      | "due_at"
      | "priority"
      | "labels"
      | "reminder_at"
      | "completed"
    >
  >;
export type TaskPatch = Partial<TaskInput>;
