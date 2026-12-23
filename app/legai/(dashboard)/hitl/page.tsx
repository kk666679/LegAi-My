import { QueueClient } from "./_components/queue-client";

export default function HITLPage() {
  return (
    <QueueClient
      title="Human-in-the-Loop"
      description="Review and approve AI agent actions requiring human authorisation."
      scope="all"
    />
  );
}
