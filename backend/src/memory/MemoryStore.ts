import { MemoryWritePayload } from "@mission-control/core";

export interface MemoryStore {
  write(memory: MemoryWritePayload): Promise<void>;
  recent(limit: number): Promise<MemoryWritePayload[]>;
  byType(memoryType: MemoryWritePayload["memoryType"], limit: number): Promise<MemoryWritePayload[]>;
}
