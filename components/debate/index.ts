export { DebateSetup } from "./debate-setup";
export type { DebateStartInput } from "./debate-setup";

export { Transcript } from "./transcript";
export { Scoreboard } from "./scoreboard";

export { DebateStatusBadge, DebateLiveState, DebateProgressInline, DebateSimulatedNotice, isDebateActive } from "./core/debate-status";

export { ParticipantList, ParticipantListHeader } from "./participants/participant-list";
export { ParticipantCard, ParticipantAvatar, ParticipantProfile, JudgeCard } from "./participants/participant-card";
export { ParticipantKindBadge, ParticipantStatus, ParticipantClassification, participantInitials } from "./participants/participant-status";

export { DebateRounds, RoundProgress } from "./rounds/round-list";

export { ArgumentList } from "./arguments/argument-list";
export { ArgumentCard } from "./arguments/argument-card";

export { DebateEvidencePanel } from "./evidence/debate-evidence-panel";

export { DebateReasoning } from "./reasoning/debate-reasoning";

export { CrossExamination } from "./cross-examination/cross-examination";

export { DebateScoreboard, MomentumIndicator } from "./scoring/scoreboard";

export { DebateTranscript } from "./transcript/transcript";

export { DebateWorkspace } from "./workspace/debate-workspace";
export { DebatePreview } from "./workspace/debate-preview";
