# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import fields, models, api

class CallArtifact(models.Model):
    _name = 'call.artifact'
    _description = 'Post-Call Artifact'
    _order = 'timestamp'

    res_model = fields.Char(required=True, index=True)
    res_id = fields.Integer(required=True, index=True)
    timestamp = fields.Float("Timestamp", help="In seconds from the start of the call") # TODO maybe call it time_offset
    artifact_type = fields.Selection([
        ('video', 'Video'),
        ('audio', 'Audio'),
        ('transcript', 'Transcript'),
        ('marker', 'Marker'),
    ], string="Type", required=True)
    transcript = fields.Text("Text Transcript", help="Text content for transcript artifacts")
    audio = fields.Binary("Audio Recording", help="Binary content for audio recordings")
    video = fields.Binary("Video Recording", help="Binary content for video recordings")
    marker = fields.Text("Marker Description", help="Description for marker artifacts")
    duration = fields.Float("Duration", help="Duration of the artifact in seconds (for video/audio segments)")

    @api.constrains('artifact_type', 'transcript', 'audio', 'video', 'marker')
    def _check_artifact_content(self):
        for record in self:
            if record.artifact_type == 'transcript' and not record.transcript:
                raise models.ValidationError("Transcript artifacts must have text content.")
            if record.artifact_type == 'audio' and not record.audio:
                raise models.ValidationError("Audio artifacts must have binary recording content.")
            if record.artifact_type == 'video' and not record.video:
                raise models.ValidationError("Video artifacts must have binary video content.")
            if record.artifact_type == 'marker' and not record.marker:
                raise models.ValidationError("Marker artifacts must have a description.")

            # Ensure only one content field is populated based on artifact_type
            if record.artifact_type == 'transcript':
                if record.audio or record.video or record.marker:
                    raise models.ValidationError("Transcript artifacts can only have text content.")
            elif record.artifact_type == 'audio':
                if record.transcript or record.video or record.marker:
                    raise models.ValidationError("Audio artifacts can only have binary recording content.")
            elif record.artifact_type == 'video':
                if record.transcript or record.audio or record.marker:
                    raise models.ValidationError("Video artifacts can only have binary video content.")
            elif record.artifact_type == 'marker':
                if record.transcript or record.audio or record.video:
                    raise models.ValidationError("Marker artifacts can only have a description.")
