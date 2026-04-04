"use client";

import { useEffect, useState } from "react";
import { AppShell } from "@/components/decki/app-shell";
import { Skeleton } from "@/components/ui/skeleton";
import {
  createWorkspaceSession,
  fetchSessions,
  fetchWorkspace,
  sendWorkspaceMessage,
} from "@/lib/api";
import {
  ChatMessage,
  SelectedArtifactId,
  SessionSummary,
  WorkspaceViewModel,
} from "@/lib/contracts";
import { getDefaultSelectedArtifactId } from "@/lib/workspace-selectors";

function buildOptimisticUserMessage(content: string): ChatMessage {
  return {
    id: `optimistic-${Date.now().toString(36)}`,
    role: "user",
    createdAt: "Now",
    content,
  };
}

function WorkspaceLoadingShell() {
  return (
    <div className="min-h-screen bg-[color:var(--decki-bg)] px-4 py-4">
      <div className="mx-auto grid min-h-[calc(100vh-2rem)] max-w-[1800px] grid-cols-[180px_minmax(0,1fr)_260px] overflow-hidden rounded-[28px] bg-white">
        <div className="bg-[color:var(--decki-rail)] p-4">
          <Skeleton className="h-6 w-20 bg-white/10" />
          <div className="mt-6 space-y-2">
            <Skeleton className="h-16 rounded-xl bg-white/8" />
            <Skeleton className="h-16 rounded-xl bg-white/8" />
            <Skeleton className="h-16 rounded-xl bg-white/8" />
          </div>
        </div>
        <div className="border-r border-[color:var(--decki-line)] p-8">
          <Skeleton className="h-8 w-72" />
          <Skeleton className="mt-5 h-16 w-full rounded-2xl" />
          <div className="mt-8 space-y-8">
            <Skeleton className="h-28 w-full rounded-2xl" />
            <Skeleton className="h-40 w-4/5 rounded-2xl" />
          </div>
        </div>
        <div className="p-5">
          <Skeleton className="h-6 w-24" />
          <div className="mt-6 space-y-4">
            <Skeleton className="h-16 w-full rounded-xl" />
            <Skeleton className="h-24 w-full rounded-xl" />
          </div>
        </div>
      </div>
    </div>
  );
}

function buildEmptyWorkspace(sessions: SessionSummary[] = []): WorkspaceViewModel {
  return {
    session: {
      id: "new-workspace",
      title: "Create workspace",
      datasetName: "No dataset loaded",
      lastUpdated: "Not started",
    },
    sessions,
    dataset: {
      fileName: "No dataset loaded",
      rowCount: 0,
      columnCount: 0,
      sourceTableName: "",
      workingTableName: "",
      workingTableVersion: 0,
      metricColumns: [],
      dimensionColumns: [],
      timeColumns: [],
    },
    datasetVersions: [],
    activeAgent: "router",
    insightSummaries: [],
    queryResults: [],
    evidenceArtifacts: [],
    sqlTrace: [],
    transformationHistory: [],
    handoffHistory: [],
    conversation: [],
  };
}

export function WorkspaceApp() {
  const [workspace, setWorkspace] = useState<WorkspaceViewModel | null>(null);
  const [sessions, setSessions] = useState<SessionSummary[]>([]);
  const [selectedArtifactId, setSelectedArtifactId] = useState<SelectedArtifactId | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isSwitchingSession, setIsSwitchingSession] = useState(false);

  useEffect(() => {
    let cancelled = false;

    async function loadInitialWorkspace() {
      try {
        setIsLoading(true);
        const sessionList = await fetchSessions();

        if (cancelled) {
          return;
        }

        setSessions(sessionList);

        const initialSessionId = sessionList[0]?.id;

        if (!initialSessionId) {
          setWorkspace(buildEmptyWorkspace(sessionList));
          setSelectedArtifactId(null);
          return;
        }

        const initialWorkspace = await fetchWorkspace(initialSessionId);

        if (cancelled) {
          return;
        }

        setWorkspace(initialWorkspace);
        setSelectedArtifactId(getDefaultSelectedArtifactId(initialWorkspace));
      } catch (loadError) {
        if (!cancelled) {
          setError(loadError instanceof Error ? loadError.message : "Failed to load workspace.");
        }
      } finally {
        if (!cancelled) {
          setIsLoading(false);
        }
      }
    }

    void loadInitialWorkspace();

    return () => {
      cancelled = true;
    };
  }, []);

  async function handleSelectSession(sessionId: string) {
    if (!workspace || workspace.session.id === sessionId) {
      return;
    }

    setError(null);
    setIsSwitchingSession(true);

    try {
      const nextWorkspace = await fetchWorkspace(sessionId);
      setWorkspace(nextWorkspace);
      setSessions(nextWorkspace.sessions);
      setSelectedArtifactId(getDefaultSelectedArtifactId(nextWorkspace));
    } catch (loadError) {
      setError(loadError instanceof Error ? loadError.message : "Failed to switch session.");
    } finally {
      setIsSwitchingSession(false);
    }
  }

  async function handleSendMessage(content: string) {
    if (!workspace) {
      return;
    }

    const trimmed = content.trim();

    if (!trimmed) {
      return;
    }

    const previousWorkspace = workspace;
    const optimisticWorkspace: WorkspaceViewModel = {
      ...workspace,
      session: {
        ...workspace.session,
        lastUpdated: "Just now",
      },
      sessions: workspace.sessions.map((session) =>
        session.id === workspace.session.id
          ? { ...session, lastUpdated: "Just now", unread: false }
          : session
      ),
      conversation: [...workspace.conversation, buildOptimisticUserMessage(trimmed)],
    };

    setError(null);
    setIsSubmitting(true);
    setWorkspace(optimisticWorkspace);

    try {
      const nextWorkspace = await sendWorkspaceMessage(workspace.session.id, trimmed);
      setWorkspace(nextWorkspace);
      setSessions(nextWorkspace.sessions);
      setSelectedArtifactId((currentSelection) => {
        if (currentSelection) {
          return currentSelection;
        }

        return getDefaultSelectedArtifactId(nextWorkspace);
      });
    } catch (submitError) {
      setWorkspace(previousWorkspace);
      setError(submitError instanceof Error ? submitError.message : "Failed to send message.");
    } finally {
      setIsSubmitting(false);
    }
  }

  async function handleCreateSession(file: File) {
    setError(null);
    setIsSubmitting(true);

    try {
      const nextWorkspace = await createWorkspaceSession(file);
      setWorkspace(nextWorkspace);
      setSessions(nextWorkspace.sessions);
      setSelectedArtifactId(getDefaultSelectedArtifactId(nextWorkspace));
    } catch (createError) {
      setError(
        createError instanceof Error
          ? createError.message
          : "Failed to create a workspace from the uploaded CSV."
      );
    } finally {
      setIsSubmitting(false);
    }
  }

  if (isLoading || !workspace) {
    return <WorkspaceLoadingShell />;
  }

  return (
    <AppShell
      workspace={{ ...workspace, sessions }}
      isBusy={isSubmitting || isSwitchingSession}
      error={error}
      selectedArtifactId={selectedArtifactId}
      onSelectArtifact={setSelectedArtifactId}
      onSelectSession={handleSelectSession}
      onCreateSession={handleCreateSession}
      onSendMessage={handleSendMessage}
    />
  );
}
