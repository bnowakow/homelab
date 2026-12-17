// Read matching received messages from Apple Mail without changing their state.
function run([since]) {
    let stage = "application";
    try {
        const mail = Application("/System/Applications/Mail.app");
        if (!mail.running()) return JSON.stringify({errorStage: "not-running"});
        const sender = "powiadomienia.kontakt@gdansk.gda.pl";
        stage = "inbox";
        const inbox = mail.inbox;
        stage = "query";
        const messages = inbox.messages.whose({dateReceived: {_greaterThan: new Date(since)}})();
        const result = [];
        stage = "metadata";
        for (const message of messages) {
            const from = message.sender().trim().toLowerCase();
            if (from !== sender && !from.endsWith("<" + sender + ">")) continue;
            const subject = message.subject().trim();
            const match = /^Nowe zgłoszenie\s+#(\d+)(?:\s+w aplikacji Gdańskiego Centrum Kontaktu)?$/i.exec(subject);
            if (!match) continue;
            stage = "content";
            result.push({number: Number(match[1]), received: message.dateReceived().toISOString(), body: message.content()});
            stage = "metadata";
        }
        return JSON.stringify({messages: result, scanned: messages.length});
    } catch (error) {
        // Stay within an allowlist of diagnostic fields. Mail headers and bodies never go to logs.
        return JSON.stringify({errorStage: stage, errorCode: Number(error.errorNumber) || null});
    }
}
