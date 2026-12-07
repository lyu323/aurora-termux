package net.lyu323.app.terminal;

import android.app.Service;

import androidx.annotation.NonNull;

import net.lyu323.app.TermuxService;
import net.lyu323.shared.termux.shell.command.runner.terminal.TermuxSession;
import net.lyu323.shared.termux.terminal.TermuxTerminalSessionClientBase;
import net.lyu323.terminal.TerminalSession;
import net.lyu323.terminal.TerminalSessionClient;

/** The {@link TerminalSessionClient} implementation that may require a {@link Service} for its interface methods. */
public class TermuxTerminalSessionServiceClient extends TermuxTerminalSessionClientBase {

    private static final String LOG_TAG = "TermuxTerminalSessionServiceClient";

    private final TermuxService mService;

    public TermuxTerminalSessionServiceClient(TermuxService service) {
        this.mService = service;
    }

    @Override
    public void setTerminalShellPid(@NonNull TerminalSession terminalSession, int pid) {
        TermuxSession termuxSession = mService.getTermuxSessionForTerminalSession(terminalSession);
        if (termuxSession != null)
            termuxSession.getExecutionCommand().mPid = pid;
    }

}
