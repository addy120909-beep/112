import { CounterfactualEngine } from "./counterfactual/CounterfactualEngine";
import { DecisionEngine } from "./decision/DecisionEngine";
import { EventPublisher } from "./events/EventPublisher";
import { LearningLoopEngine } from "./learning/LearningLoopEngine";
import { loadConfig } from "./config";
import { MarketFeedSimulator } from "./market/MarketFeedSimulator";
import { InMemoryMemoryStore } from "./memory/InMemoryMemoryStore";
import { MemorySystem } from "./memory/MemorySystem";
import { MindStateService } from "./mind/MindStateService";
import { NarrativeEngine } from "./narrative/NarrativeEngine";
import { PerceptionEngine } from "./perception/PerceptionEngine";
import { DocumentaryEngine } from "./pipeline/DocumentaryEngine";

const config = loadConfig();
const engine = new DocumentaryEngine(
  new MarketFeedSimulator(config.symbol, config.tickIntervalMs),
  new EventPublisher(config.gatewayUrl),
  new PerceptionEngine(),
  new MindStateService(),
  new DecisionEngine(),
  new NarrativeEngine(),
  new MemorySystem(new InMemoryMemoryStore()),
  new CounterfactualEngine(),
  new LearningLoopEngine()
);

engine.start();
console.log(`AI Trader Documentary backend started. Publishing to ${config.gatewayUrl}`);

process.on("SIGINT", () => {
  engine.stop();
  process.exit(0);
});

process.on("SIGTERM", () => {
  engine.stop();
  process.exit(0);
});
