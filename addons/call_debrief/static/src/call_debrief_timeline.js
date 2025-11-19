/** @odoo-module **/

import { Component, onWillUnmount, useRef } from "@odoo/owl";
import { formatTimestamp } from "./call_debrief_utils";

export class CallDebriefTimeline extends Component {
    static template = "mail.CallDebriefTimeline";
    static props = {
        totalDuration: { type: Number },
        parsedTranscript: { type: Array, optional: true },
        artifacts: { type: Array },
        onSeek: { type: Function },
        currentTime: { type: Number, optional: true },
    };

    setup() {
        this.formatTimestamp = formatTimestamp;
        this.timelineRef = useRef("timeline");
        this.isDragging = false;

        onWillUnmount(() => {
            window.removeEventListener("mousemove", this.onDragMove);
            window.removeEventListener("mouseup", this.onDragEnd);
        });
    }

    onDragStart(event) {
        this.isDragging = true;
        window.addEventListener("mousemove", this.onDragMove);
        window.addEventListener("mouseup", this.onDragEnd);
        this.updateSeek(event);
    }

    onDragMove = (event) => {
        if (this.isDragging) {
            this.updateSeek(event);
        }
    };

    onDragEnd = () => {
        this.isDragging = false;
        window.removeEventListener("mousemove", this.onDragMove);
        window.removeEventListener("mouseup", this.onDragEnd);
    };

    onSegmentClick(ev, artifact) {
        ev.stopPropagation(); // Prevent the mousedown on the parent from firing
        this.props.onSeek(artifact.timestamp || 0, true);  // TODO named parameters?
    }

    updateSeek(event) {
        if (!this.timelineRef.el) {
            return;
        }
        const timelineRect = this.timelineRef.el.getBoundingClientRect();
        const clickX = event.clientX - timelineRect.left;
        const timelineWidth = timelineRect.width;
        const progress = Math.max(0, Math.min(1, clickX / timelineWidth));
        const newTimestamp = progress * this.props.totalDuration;

        this.props.onSeek(newTimestamp);
    }

    get formattedTotalDuration() {
        const minutes = Math.floor(this.props.totalDuration / 60);
        const seconds = Math.floor(this.props.totalDuration % 60);
        return `${minutes.toString().padStart(2, "0")}:${seconds.toString().padStart(2, "0")}`;
    }
}
