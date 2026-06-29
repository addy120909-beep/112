import { MemoryWritePayload } from "@mission-control/core";
import { MemoryStore } from "./MemoryStore";

export class InMemoryMemoryStore implements MemoryStore {
  private readonly records: MemoryWritePayload[] = [];

  async write(memory: MemoryWritePayload): Promise<void> {
    this.records.push(memory);
    if (this.records.length > 5000) {
      this.records.shift();
    }
  }

  async recent(limit: number): Promise<MemoryWritePayload[]> {
    return this.records.slice(Math.max(0, this.records.length - limit));
  }

  async byType(memoryType: MemoryWritePayload["memoryType"], limit: number): Promise<MemoryWritePayload[]> {
    return this.records.filter((record) => record.memoryType === memoryType).slice(-limit);
  }
}
