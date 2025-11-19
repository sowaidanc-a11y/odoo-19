# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

import base64
import logging
from odoo import api, SUPERUSER_ID
from odoo.tools import file_open

_logger = logging.getLogger(__name__)

def _devdata_post_init_hook(env):
    """This hook is executed after the module is installed."""
    _logger.info("Running devdata post-init hook...")
    demo_history = env.ref('devdata.demo_call_history', raise_if_not_found=False)
    if not demo_history:
        _logger.warning("Could not find 'devdata.demo_call_history' record. Skipping artifact creation.")
        return

    if env['call.artifact'].search_count([('res_id', '=', demo_history.id), ('res_model', '=', 'discuss.call.history')]) > 0:
        _logger.info("Demo artifacts already exist for 'devdata.demo_call_history'. Skipping creation.")
        return

    _logger.info("Creating demo artifacts for 'devdata.demo_call_history'...")
    try:
        transcript = file_open('devdata/fixtures/transcript.srt').read()

        with file_open('devdata/fixtures/video.mp4', 'rb') as video_file:
            video = base64.b64encode(video_file.read())

        with file_open('devdata/fixtures/audio.m4a', 'rb') as audio_file:
            audio = base64.b64encode(audio_file.read())

        env['call.artifact'].create([
            {
                'res_id': demo_history.id,
                'res_model': 'discuss.call.history',
                'artifact_type': 'transcript',
                'transcript': transcript,
            },
            {
                'res_id': demo_history.id,
                'res_model': 'discuss.call.history',
                'artifact_type': 'video',
                'video': video,
                'duration': 2*60+41,
            },
            {
                'res_id': demo_history.id,
                'res_model': 'discuss.call.history',
                'artifact_type': 'audio',
                'audio': audio,
                'duration': 2*60+41,
            },
        ])

        # Call 2 has partial recording and transcript
        demo_history_2 = env.ref('devdata.demo_call_history_2', raise_if_not_found=False)
        if demo_history_2 and not env['call.artifact'].search([('res_id', '=', demo_history_2.id), ('res_model', '=', 'discuss.call.history')]):
            _logger.info("Creating partial artifacts for 'devdata.demo_call_history_2'...")

            # Transcript and corresponding audio artifacts  in the start of the call
            env['call.artifact'].create([
                {
                    'res_id': demo_history_2.id,
                    'res_model': 'discuss.call.history',
                    'artifact_type': 'transcript',
                    'transcript': file_open('devdata/fixtures/transcript_from_10_to_20s.srt').read(),
                    'timestamp': 10.0,  # This transcript's content starts at the 10s mark of the call
                }
            ])
            with file_open('devdata/fixtures/audio_from_10_to_20s.m4a', 'rb') as audio_file:
                env['call.artifact'].create([
                    {
                        'res_id': demo_history_2.id,
                        'res_model': 'discuss.call.history',
                        'artifact_type': 'audio',
                        'audio': base64.b64encode(audio_file.read()),
                        'timestamp': 10.0,
                        'duration': 10.0,
                    }
                ])

            # Transcript and corresponding audio artifacts  in the middle of the call
            env['call.artifact'].create([
                {
                    'res_id': demo_history_2.id,
                    'res_model': 'discuss.call.history',
                    'artifact_type': 'transcript',
                    'transcript': file_open('devdata/fixtures/transcript_from_60_to_100s.srt').read(),
                    'timestamp': 60.0,
                }
            ])
            with file_open('devdata/fixtures/audio_from_60_to_100s.m4a', 'rb') as audio_file:
                env['call.artifact'].create([
                    {
                        'res_id': demo_history_2.id,
                        'res_model': 'discuss.call.history',
                        'artifact_type': 'audio',
                        'audio': base64.b64encode(audio_file.read()),
                        'timestamp': 60.0,
                        'duration': 40.0,
                    }
                ])

        _logger.info("Successfully created demo artifacts.")
    except Exception as e:
        _logger.error("Failed to create demo artifacts: %s", e)
