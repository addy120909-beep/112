import { loadConfig } from "./config";
import { StreamGateway } from "./StreamGateway";

const gateway = new StreamGateway(loadConfig());
gateway.listen();
