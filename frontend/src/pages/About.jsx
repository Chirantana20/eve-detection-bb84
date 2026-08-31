function About() {
  return (
    <section>
      <p className="eyebrow">About</p>
      <h1 style={{ fontSize: "3.5rem", fontWeight: "bold", marginBottom: "1rem" }}>QKD Monitor</h1>
      <p className="page-intro">
        A frontend for inspecting quantum key distribution monitoring data.
      </p>

      {/* Introduction Section */}
      <article style={{ marginTop: "3rem", marginBottom: "3rem" }}>
        <h2 style={{ fontSize: "2rem", fontWeight: "bold", marginBottom: "1rem" }}>Page Introduction</h2>
        <p>
          A diagnostic layer for quantum key distribution — one that tells you not just whether something is wrong with a QKD link, but what, so a fault can actually be fixed rather than just flagged.
        </p>
      </article>

      {/* Core Problem Section */}
      <article style={{ marginBottom: "3rem" }}>
        <h2 style={{ fontSize: "2rem", fontWeight: "bold", marginBottom: "1rem" }}>Beyond "attack or no attack"</h2>
        <p>
          Most QKD monitoring stops at a single question: is the observed error rate low enough to trust the key? If the QBER crosses a threshold, the session is aborted — but that one number can't tell you why it crossed. An eavesdropper intercepting photons and a laser drifting out of calibration can produce a similar-looking bump in the error rate, yet they call for completely different responses: one is a security incident, the other is a maintenance ticket.
        </p>
        
        <p>
          This project treats that distinction as the actual problem worth solving. Instead of a binary "threat / no threat" verdict, the classifier is trained to separate ten distinct root causes — from a genuine intercept-resend attack down to specific, named device imperfections: source-intensity fluctuation, detector efficiency mismatch, afterpulsing, dead-time loss, and phase or state-preparation drift. Each fault type leaves a different statistical signature across the 83 features derived from decoy-state click counts, and a model that's learned those signatures can point at the likely cause instead of just raising an alarm.
        </p>
      </article>

      {/* Impact Section */}
      <article style={{ marginBottom: "2rem" }}>
        <h2 style={{ fontSize: "2rem", fontWeight: "bold", marginBottom: "1rem" }}>Why this matters going forward</h2>
        <p>
          QKD is moving out of physics labs and into real infrastructure — metro fiber links, national quantum-secure networks, and early satellite-to-ground channels. At lab scale, a link going down for a few hours while an engineer manually characterizes the problem is an inconvenience. At the scale of a production security link, or a quantum network with dozens of nodes, that kind of downtime is expensive, and "just abort and investigate manually" doesn't scale.
        </p>
        
        <p style={{ marginBottom: "1rem" }}>
          Automatic fault attribution changes that equation in a few concrete ways:
        </p>
        
        <ul style={{ marginBottom: "1.5rem", paddingLeft: "1.5rem" }}>
          <li style={{ marginBottom: "0.75rem" }}>
            <b>Faster recovery.</b> A system that can say "this looks like detector efficiency mismatch" rather than just "QBER too high" lets an operator jump straight to recalibrating or swapping a specific component, instead of working through a checklist of possible causes.
          </li>
          <li style={{ marginBottom: "0.75rem" }}>
            <b>Fewer false security responses.</b> Treating every anomaly as a possible attacker means every device hiccup triggers a security-grade response — re-keying, session teardown, incident review. Distinguishing benign drift from actual eavesdropping keeps that response proportionate, and reserves the costly path for when it's actually warranted.
          </li>
          <li style={{ marginBottom: "0.75rem" }}>
            <b>Continuous health monitoring, not just pass/fail.</b> Classifying faults in real time — the way the session monitor here streams and scores each session as it happens — turns QBER from a single gatekeeping number into an ongoing signal about the physical health of the hardware, catching gradual drift (a laser aging, a detector degrading) before it gets bad enough to fail outright.
          </li>
          <li>
            <b>A path toward self-calibrating links.</b> The natural next step past detection and classification is automated correction — a system that not only identifies "intensity fluctuation" but adjusts the source and re-verifies, closing the loop without manual intervention. Reliable fault attribution is the prerequisite for that.
          </li>
        </ul>
        
        <p>
          As QKD deployments grow past single point-to-point demonstration links into larger, always-on networks, this kind of interpretable, cause-aware monitoring is what makes them operable day to day — not just secure in principle, but maintainable in practice.
        </p>
      </article>
    </section>
  )
}

export default About
