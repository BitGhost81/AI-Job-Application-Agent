import os
import subprocess
import json
import csv
import time

def run_browser_act(args, input_str=None):
    user_profile = os.environ.get('USERPROFILE')
    browser_act_path = os.path.join(user_profile, '.local', 'bin', 'browser-act.exe')
    
    cmd = [browser_act_path] + args
    result = subprocess.run(cmd, input=input_str, capture_output=True, text=True, encoding='utf-8')
    if result.returncode != 0:
        raise Exception(f"Command failed with exit code {result.returncode}: {result.stderr or result.stdout}")
    return result.stdout

def main():
    browser_id = "chrome_local_101534027300733020"
    session_name = "linkedin-scraper-session"
    url = "https://www.linkedin.com/jobs/search/?keywords=Java%20Developer&location=Bengaluru%2C%20Karnataka%2C%20India"
    
    print("Opening browser session...")
    run_browser_act(["--session", session_name, "browser", "open", browser_id, url, "--headed"])
    
    print("Waiting for job cards to load...")
    try:
        run_browser_act(["--session", session_name, "wait", "--selector", ".job-card-list__title--link", "--state", "visible", "--timeout", "20000"])
    except Exception as e:
        print("Wait selector timed out or encountered an issue, proceeding anyway:", e)
    
    # Javascript code to scroll, click cards, and extract details
    js_code = """
    (async () => {
        const results = [];
        const seenKeys = new Set();
        
        // Find the scrollable list container on the left
        const listContainer = document.querySelector('.jobs-search-results-list') || 
                              document.querySelector('.scaffold-layout__list') || 
                              document.querySelector('.jobs-search-results-list__list') ||
                              document.querySelector('div[class*="jobs-search-results"]') ||
                              window;
        
        console.log("Starting scroll-extract loop...");
        let attempts = 0;
        
        while (results.length < 10 && attempts < 25) {
            attempts++;
            const cards = Array.from(document.querySelectorAll('.job-card-list__title--link'));
            console.log("Attempt " + attempts + ": Found " + cards.length + " visible cards.");
            
            for (let i = 0; i < cards.length; i++) {
                const card = cards[i];
                const cardText = card.innerText.trim();
                const cardId = card.id || '';
                const key = cardId + "_" + cardText;
                
                if (!seenKeys.has(key)) {
                    seenKeys.add(key);
                    
                    console.log("Clicking and extracting job " + (results.length + 1) + "...");
                    card.click();
                    await new Promise(r => setTimeout(r, 2500)); // wait for details to load
                    
                    const title = document.querySelector('.job-details-jobs-unified-top-card__job-title, .jobs-unified-top-card__job-title, .job-details-jobs-unified-top-card__job-title a')?.innerText || cardText;
                    const company = document.querySelector('.job-details-jobs-unified-top-card__company-name, .jobs-unified-top-card__company-name, .job-details-jobs-unified-top-card__company-name a')?.innerText || '';
                    const location = document.querySelector('.job-details-jobs-unified-top-card__bullet, .jobs-unified-top-card__bullet')?.innerText || '';
                    const details = document.querySelector('#job-details');
                    const description = details ? details.innerText : 'Not found';
                    const link = card.href || '';
                    
                    results.push({
                        index: results.length + 1,
                        title: title.replace(/\\n/g, ' ').trim(),
                        company: company.replace(/\\n/g, ' ').trim(),
                        location: location.replace(/\\n/g, ' ').trim(),
                        link: link.trim(),
                        description: description.trim()
                    });
                    
                    if (results.length >= 10) {
                        break;
                    }
                }
            }
            
            if (results.length >= 10) {
                break;
            }
            
            // Scroll down a bit to trigger virtual list updates
            console.log("Scrolling down to load more cards...");
            listContainer.scrollBy?.(0, 450);
            await new Promise(r => setTimeout(r, 1500));
        }
        
        return JSON.stringify(results);
    })()
    """
    
    print("Starting extraction via browser JS evaluation...")
    js_output = run_browser_act(["--session", session_name, "eval", "--stdin"], input_str=js_code)
    
    # Extract JSON array from output
    try:
        data = json.loads(js_output.strip())
    except Exception as e:
        start_idx = js_output.find('[')
        end_idx = js_output.rfind(']')
        if start_idx != -1 and end_idx != -1:
            data = json.loads(js_output[start_idx:end_idx+1])
        else:
            raise Exception(f"Failed to parse output as JSON. Output was: {js_output}") from e
            
    print(f"Extracted {len(data)} jobs. Writing to CSV...")
    csv_file = "linkedin_java_jobs_bangalore.csv"
    
    with open(csv_file, mode='w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(["Index", "Job Title", "Company", "Location", "Link", "Job Description"])
        for job in data:
            writer.writerow([
                job.get("index"),
                job.get("title"),
                job.get("company"),
                job.get("location"),
                job.get("link"),
                job.get("description")
            ])
            
    print(f"Successfully wrote data to {csv_file}")
    
    # Close session
    print("Closing browser session...")
    run_browser_act(["session", "close", session_name])

if __name__ == '__main__':
    main()
