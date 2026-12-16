fade.onFader(v => fade.log(`fader ${v.toFixed(3)}`));
fade.onKnob(v => fade.log(`knob ${v.toFixed(3)}`));
fade.log("Move the fader or knob.");
