/** @odoo-module **/

import { Component, useState, onWillStart, useRef, onMounted, onWillUnmount, onWillUpdateProps } from "@odoo/owl";
import { formatTimestamp } from "./call_debrief_utils";
import { CallDebriefTimeline } from "./call_debrief_timeline";
import { parseSRT } from "./parse_srt";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { standardFieldProps } from "@web/views/fields/standard_field_props";

export class CallDebrief extends Component {
    static template = "call_debrief.CallDebrief";
    static props = {
        ...standardFieldProps,
        startDtField: { type: String },
        endDtField: { type: String },
    };

    static validate(props) {
        if (!props.startDtField) {
            throw new Error("The 'startDtField' prop is required for the CallDebrief widget.");
        }
        if (!props.endDtField) {
            throw new Error("The 'endDtField' prop is required for the CallDebrief widget.");
        }
    }

    static components = { CallDebriefTimeline };

    setup() {
        this.orm = useService("orm");
        this.videoPlayerRef = useRef("videoPlayer");
        this.transcriptContainerRef = useRef("transcriptContainer"); // New ref for the transcript container
        this.highlightedLineRef = null; // To keep track of the currently highlighted line
        this.formatTimestamp = formatTimestamp; // Make utility function available to template
        this.state = useState({
            artifacts: [],
            currentTime: 0,
            totalDuration: 0,
            playableArtifact: null,
            playableArtifacts: [],
            parsedTranscript: [],
            hasTranscript: false,
        });

        onWillStart(() => this._loadData(this.props));

        onWillUpdateProps(async (nextProps) => {
            const oldIds = JSON.stringify(this.props.record.data[this.props.name]?.currentIds || []);
            const newIds = JSON.stringify(nextProps.record.data[nextProps.name]?.currentIds || []);
            if (oldIds !== newIds) {
                await this._loadData(nextProps);
            }
        });

        onMounted(() => {
            if (this.videoPlayerRef.el) {
                // Only add loadeddata listener initially; timeupdate is managed dynamically
                this.videoPlayerRef.el.addEventListener("loadeddata", this._onMediaLoaded);
            }
        });

        onWillUnmount(() => {
            if (this.videoPlayerRef.el) {
                this.videoPlayerRef.el.removeEventListener("timeupdate", this.onTimeUpdate);
                this.videoPlayerRef.el.removeEventListener("loadeddata", this._onMediaLoaded);
            }
        });
    }

    async _loadData(props) {
        let totalDurationFromDates = 0;
        const parentRecordData = props.record.data;
        const startDtFieldName = props.startDtField;
        const endDtFieldName = props.endDtField;

        if (startDtFieldName && endDtFieldName && parentRecordData[startDtFieldName] && parentRecordData[endDtFieldName]) {
            const start = new Date(parentRecordData[startDtFieldName]);
            const end = new Date(parentRecordData[endDtFieldName]);
            totalDurationFromDates = (end - start) / 1000;
        }

        const artifactIds = parentRecordData[props.name].currentIds;

        if (!artifactIds || !artifactIds.length) {
            this.state.totalDuration = totalDurationFromDates; // Use date duration even if no artifacts
            // Reset state when there are no artifacts
            this.state.artifacts = [];
            this.state.playableArtifact = null;
            this.state.playableArtifacts = [];
            this.state.parsedTranscript = [];
            this.state.hasTranscript = false;
            this.state.currentTime = 0;
            return;
        }
        const modelName = props.record.fields[props.name].relation;
        const artifactsData = await this.orm.read(modelName, artifactIds, [
            "artifact_type",
            "transcript",
            "audio",
            "video",
            "marker",
            "duration",
            "timestamp", // Include timestamp for all artifacts
        ]);

        let allParsedTranscriptLines = [];
        let maxArtifactTime = 0;

        // Process transcript artifacts
        const transcriptArtifacts = artifactsData.filter((a) => a.artifact_type === "transcript");
        for (const transcriptArtifact of transcriptArtifacts) {
            const offset = transcriptArtifact.timestamp || 0;
            const parsedLines = parseSRT(transcriptArtifact.transcript);
            for (const line of parsedLines) {
                line.startTime += offset;
                line.endTime += offset;
                allParsedTranscriptLines.push(line);
            }
        }
        // Sort all transcript lines by their adjusted startTime
        this.state.parsedTranscript = allParsedTranscriptLines.sort((a, b) => a.startTime - b.startTime);
        this.state.hasTranscript = this.state.parsedTranscript.length > 0;

        // Determine max duration from artifacts (fallback if no dates or to extend if artifacts go beyond dates)
        for (const artifact of artifactsData) {
            const start = artifact.timestamp || 0;
            const duration = artifact.duration || 0;
           maxArtifactTime = Math.max(maxArtifactTime, start + duration);
        }
        if (this.state.parsedTranscript.length > 0) {
            const lastTranscriptLine = this.state.parsedTranscript[this.state.parsedTranscript.length - 1];
            maxArtifactTime = Math.max(maxArtifactTime, lastTranscriptLine.endTime);
        }

        // Final total duration: prioritize dates, then artifacts
        this.state.totalDuration = Math.max(totalDurationFromDates, maxArtifactTime);
 
        // Handle all playable media
        this.state.playableArtifacts = artifactsData
            .filter((a) => a.artifact_type === "video" || a.artifact_type === "audio")
            .sort((a, b) => (a.timestamp || 0) - (b.timestamp || 0)); // Sort by start time

        // Set the initial playable artifact
        this.state.playableArtifact = this.state.playableArtifacts[0] || null;

        if (this.state.playableArtifact) {
            const type = this.state.playableArtifact.artifact_type;
            const id = this.state.playableArtifact.id;
            this.state.playableArtifact.mediaUrl = `/web/content/${modelName}/${id}/${type}`;
        }
        // Store all artifacts for the timeline component, as it needs all types (markers, etc.)
        this.state.artifacts = artifactsData;
        // Reset currentTime when loading new data
        this.state.currentTime = 0;
    }

    _onMediaLoaded = () => {
        // Re-attach timeupdate listener now that media is loaded and stable
        if (this.videoPlayerRef.el) {
            this.videoPlayerRef.el.addEventListener("timeupdate", this.onTimeUpdate);
        }

        const timestamp = this.state.currentTime;
        const shouldPlay = this._shouldPlayAfterLoad;
        this._shouldPlayAfterLoad = false; // Reset the flag

        if (this.state.playableArtifact && this.videoPlayerRef.el) {
            const artifactOffset = this.state.playableArtifact.timestamp || 0;
            this.videoPlayerRef.el.currentTime = timestamp - artifactOffset;
            if (shouldPlay) {
                this.videoPlayerRef.el.play();
            }
        }
    }

    onTimeUpdate = (ev) => {
        if (this.state.playableArtifact) {
            const artifactOffset = this.state.playableArtifact.timestamp || 0;
            const mediaCurrentTime = ev.target.currentTime;
            // Convert media time back to master call time
            this.state.currentTime = mediaCurrentTime + artifactOffset;
            this.updateTranscriptHighlight(this.state.currentTime);
        }
    };

    seek = (timestamp, autoplay = false) => {
        // Always update the master timeline state and transcript highlight immediately
        this.state.currentTime = timestamp;
        this.updateTranscriptHighlight(timestamp);

        const targetArtifact = this.state.playableArtifacts.find(artifact =>
            timestamp >= (artifact.timestamp || 0) &&
            timestamp < (artifact.timestamp || 0) + (artifact.duration || 0)
        );

        if (targetArtifact) {
            // If the target artifact is not the one currently loaded, switch it
            if (!this.state.playableArtifact || targetArtifact.id !== this.state.playableArtifact.id) {
                // Detach timeupdate listener before changing media source
                if (this.videoPlayerRef.el) {
                    this.videoPlayerRef.el.removeEventListener("timeupdate", this.onTimeUpdate);
                }
                const modelName = this.props.record.fields[this.props.name].relation;
                targetArtifact.mediaUrl = `/web/content/${modelName}/${targetArtifact.id}/${targetArtifact.artifact_type}`;
                this.state.playableArtifact = targetArtifact;
                this._shouldPlayAfterLoad = autoplay; // Store autoplay preference
                return;
            }

            // If the correct artifact is already loaded, just seek within it
            if (this.videoPlayerRef.el) {
                const mediaTime = timestamp - (targetArtifact.timestamp || 0);
                this.videoPlayerRef.el.currentTime = mediaTime;
                if (autoplay) {
                    this.videoPlayerRef.el.play();
                }
            }
        } else {
            // If the seek is outside the bounds of any media, pause the player
            if (this.videoPlayerRef.el) {
                this.videoPlayerRef.el.pause();
            }
        }
    };

    updateTranscriptHighlight = (timestamp) => {
        // Find the closest transcript line
        if (this.state.parsedTranscript && this.state.parsedTranscript.length > 0) {
            let closestLine = null;
            for (const line of this.state.parsedTranscript) {
                if (line.startTime <= timestamp) {
                    closestLine = line;
                } else {
                    break; // Lines are sorted by startTime
                }
            }

            if (closestLine) {
                const lineElement = this.transcriptContainerRef.el.querySelector(
                    `[data-timestamp="${closestLine.startTime}"]`
                );

                if (lineElement) {
                    // Remove highlight from previous line
                    if (this.highlightedLineRef && this.highlightedLineRef !== lineElement) {
                        this.highlightedLineRef.classList.remove(
                            "o-CallDebrief-transcript-highlight"
                        );
                    }
                    // Add highlight to current line
                    lineElement.classList.add("o-CallDebrief-transcript-highlight");
                    this.highlightedLineRef = lineElement;

                    // Scroll into view
                    lineElement.scrollIntoView({
                        behavior: "smooth",
                        block: "center",
                    });
                }
            }
        }
    };

    onTranscriptLineClick = (line) => {
        this.seek(line.startTime);
    };
}

export const callDebriefField = {
    component: CallDebrief,
    displayName: "Call Debrief",
    supportedOptions: [
        {
            label: "Start Date Field",
            name: "start_dt_field",
            type: "string",
        },
        {
            label: "End Date Field",
            name: "end_dt_field",
            type: "string",
        },
    ],
    supportedTypes: ["one2many"],
    extractProps: ({ options }) => ({
        startDtField: options.start_dt_field,
        endDtField: options.end_dt_field,
    }),
};

registry.category("fields").add("call_debrief", callDebriefField);
