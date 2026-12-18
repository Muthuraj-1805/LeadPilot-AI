"""Exercise LeadPilot in Chromium against a real, isolated Uvicorn server."""
import argparse
from datetime import datetime, timedelta
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright

from leadpilot.workflow import CRM, normalize


def verify(page, base, db, images, pause):
    def tab(key):
        page.locator(f'nav [data-tab="{key}"]').click()

    def submit():
        button = page.get_by_role('button', name='Run qualification workflow')
        button.click()
        expect(button).to_be_enabled()
        expect(page.locator('#notice')).not_to_contain_text('Processing enquiry')

    def reply(card, message):
        card.get_by_role('button', name='Simulate a reply').click()
        expect(page.locator('#message')).to_be_focused()
        expect(card).to_be_empty()
        page.locator('#message').fill(message)
        submit()

    def sample(index, source='website'):
        page.locator(f'[data-sample="{index}"]').click()
        page.locator('#source').select_option(source)
        submit()

    def snapshot(name):
        if images:
            page.screenshot(path=images / f'{name}.png', full_page=True)

    page.goto(base)
    expect(page.get_by_text('No enquiries yet.', exact=False)).to_be_visible()
    pause()
    page.locator('#new').click()
    sample(0)
    card = page.locator('#captureResult')
    expect(card.get_by_text('booking invite · simulated', exact=False)).to_be_visible()
    card.get_by_text('Audit history').click()
    expect(card.get_by_text('model output', exact=True)).to_be_visible()
    card.get_by_text('Audit history').click()
    snapshot('qualification')
    pause()
    submit()
    expect(page.locator('#notice')).to_contain_text('Duplicate event ignored')
    expect(card.get_by_text('booking invite · simulated', exact=False)).to_have_count(1)
    pause()
    card.get_by_role('button', name='Request consultation').click()
    expect(page.locator('#notice')).to_contain_text('Choose a preferred date and time')
    slot = (datetime.now() + timedelta(days=2)).strftime('%Y-%m-%dT%H:%M')
    card.locator('[data-slot]').fill(slot)
    card.get_by_role('button', name='Request consultation').click()
    expect(page.locator('#notice')).to_contain_text('Simulated consultation request saved')
    expect(card.get_by_text('Consultation · simulated', exact=True)).to_be_visible()
    pause()
    sample(1, 'instagram')
    expect(card).to_contain_text('What budget range are you considering?')
    pause()
    reply(card, 'Budget 25000, next month.')
    expect(page.locator('#source')).to_have_value('instagram')
    expect(card).to_contain_text('Thanks for your interest in our AI automation services.')
    pause()
    reply(card, 'Please unsubscribe.')
    expect(card).to_contain_text('Opted-out')
    reply(card, 'I approve. Need an urgent chatbot, budget 100000.')
    expect(card).to_contain_text('2/3 automated messages')
    pause()
    sample(2)
    expect(card).to_contain_text('Parked')
    pause()
    sample(3)
    expect(card).to_contain_text('potential prompt manipulation')
    expect(card).to_contain_text('0/3 automated messages')
    tab('review')
    page.get_by_role('button', name='Adversarial Demo').click()
    review = page.locator('#reviewDetail')
    review.get_by_role('button', name='Accept handover').click()
    expect(page.locator('#notice')).to_contain_text('Handover accepted')
    pause()
    review.get_by_role('button', name='Close lead').click()
    expect(page.locator('#reviewList')).to_contain_text('No leads awaiting review')
    sample_five = page.locator('[data-sample="4"]')
    tab('capture')
    sample_five.click()
    page.locator('#source').select_option('website')
    before = page.locator('#event').input_value()
    page.get_by_role('button', name='New ID').click()
    assert page.locator('#event').input_value() != before
    submit()
    expect(card).to_contain_text('sensitive enquiry')
    pause()
    tab('overview')
    expect(page.locator('#stats')).to_contain_text('Total leads5')
    snapshot('overview')
    page.get_by_role('button', name='View CRM').click()
    page.get_by_role('searchbox').fill('student')
    expect(page.locator('#all tbody tr')).to_have_count(1)
    page.locator('#filter').select_option('Hot')
    expect(page.locator('#all')).to_contain_text('No matching leads')
    page.get_by_role('searchbox').clear()
    page.get_by_role('button', name='Asha Demo').click()
    expect(page.locator('#detail')).to_contain_text('Consultation')
    pause()
    tab('evaluation')
    expect(page.get_by_role('heading', name='Confusion matrix').first).to_be_visible()
    expect(page.get_by_role('heading', name='Confusion matrix')).to_have_count(2)
    if page.locator('[data-eval="live"]').count():
        expect(page.get_by_role('heading', name='Live model evaluation')).to_be_visible()
        page.locator('[data-eval="offline"]').click()
        expect(page.get_by_role('heading', name='Offline baseline')).to_be_visible()
        page.locator('[data-eval="live"]').click()
        expect(page.get_by_role('heading', name='Live model evaluation')).to_be_visible()
    page.get_by_text('Precision and recall', exact=True).first.click()
    expect(page.get_by_text('Hot · Precision', exact=False).first).to_be_visible()
    snapshot('evaluation')
    pause()
    tab('errors')
    expect(page.locator('#errorList')).to_contain_text('No recorded errors')
    event = normalize('website', {'submission_id':'failure-test','email':'failure@example.test',
                                  'name':'Failure Demo','message':'Need a website.'})
    with patch.dict(os.environ, {'DELIVERY_WEBHOOK_URL':'https://example.test'}), \
            patch('urllib.request.urlopen', side_effect=TimeoutError):
        CRM(db).ingest(event)
    tab('errors')
    expect(page.locator('#errorList')).to_contain_text('Delivery failed after 3 attempts')
    page.get_by_role('button', name='Open lead').click()
    expect(page.locator('#detail')).to_contain_text('clarification · failed')
    pause()
    if not images:
        return
    page.set_viewport_size({'width':390, 'height':844})
    tab('overview')
    expect(page.locator('#stats')).to_be_visible()
    assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
    snapshot('mobile')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--screenshots', type=Path)
    parser.add_argument('--record', type=Path)
    parser.add_argument('--channel', default='msedge')
    args = parser.parse_args()
    if args.screenshots:
        args.screenshots.mkdir(parents=True, exist_ok=True)
    if args.record:
        args.record.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as folder:
        db = str(Path(folder) / 'browser.sqlite')
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0))
            port = sock.getsockname()[1]
        base = f'http://127.0.0.1:{port}'
        env = os.environ | dict(LEADPILOT_DB=db, EXTRACTOR='offline', DELIVERY_WEBHOOK_URL='', GOOGLE_ACCESS_TOKEN='')
        server = subprocess.Popen([sys.executable,'-m','uvicorn','leadpilot.api:app','--host','127.0.0.1',
                                   '--port',str(port),'--log-level','warning'], env=env)
        try:
            for _ in range(50):
                try:
                    with urllib.request.urlopen(base + '/api/health',timeout=1):
                        break
                except OSError:
                    time.sleep(.2)
            else:
                raise RuntimeError('Uvicorn did not start')
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(channel=args.channel)
                options = {'viewport':{'width':1280,'height':850}}
                if args.record:
                    options.update(record_video_dir=args.record, record_video_size=options['viewport'])
                context = browser.new_context(**options)
                page = context.new_page()
                console_errors = []
                page.on('pageerror', lambda error: console_errors.append(str(error)))
                page.on('console', lambda message: console_errors.append(message.text) if message.type == 'error' else None)
                pause = (lambda: page.wait_for_timeout(15000)) if args.record else (lambda: None)
                try:
                    verify(page, base, db, args.screenshots, pause)
                    assert not console_errors, console_errors
                    print('Browser verification passed with no console errors.', flush=True)
                finally:
                    context.close()
                    if args.record and page.video:
                        print(f'Recording saved to {page.video.path()}', flush=True)
                    browser.close()
        finally:
            server.terminate()
            server.wait(timeout=10)


if __name__ == '__main__':
    main()
