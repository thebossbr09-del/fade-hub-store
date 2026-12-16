const s = fade.settings;
fade.onFader(v => fade.osc.send(s.host, s.port, s.faderPath, v));
fade.onKnob(v => fade.osc.send(s.host, s.port, s.knobPath, v));
fade.log(`Sending to ${s.host}:${s.port}`);
