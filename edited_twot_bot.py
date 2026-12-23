#! /usr/bin/python3

import sys
import signal
import argparse
import pprint
import json
from time import sleep, localtime, strftime
from datetime import datetime
from random import randint

# Web Scraping, Parsing imports:
import getpass
import requests, webbrowser, bs4
from selenium import webdriver
from selenium.webdriver.firefox.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# global variables
abs_dir = os.path.dirname(os.path.abspath(__file__)) #<-- absolute path to directory
# paths to files
path_creds = os.path.join(abs_dir, 'credentials.txt')
path_scrp_dmp = os.path.join(abs_dir, 'nostr_scrape_dump.txt')
path_log = os.path.join(abs_dir, 'log.txt')
#browser = webdriver.Firefox()


# record certain events in log.txt
def log(s):
    t = strftime("%Y%b%d %H:%M:%S", localtime()) + " " + s

    with open(path_log, 'a') as l:
        l.write(t + "\n")

    # also print truncated log to screen
    p = t[:90] + (t[90:] and '..')
    print(p)

def wait(min, max):
    wt = randint(min, max)
    print("sleeping " + str(wt) + "s...")
    sleep(wt)

def handleError(e, scrn_name):
    if "Could not authenticate you" in e.reason:
        log("Authentication failed: check credentials for validity - " + e.reason)
        return 3

# get authentication credentials
def authNostr(t_bro):

    global path_creds
    global path_scrp_dmp
    global path_log

    # get authorization credentials from credentials file
    with open(cred_path, 'r') as creds:

        # init empty array to store credentials
        cred_lines = [None] * 2

        # strip end of line characters and any trailing spaces, tabs off credential lines
        cred_lines_raw = creds.readlines()
        for i in range(len(cred_lines_raw)):
            cred_lines[i] = (cred_lines_raw[i].strip())

        # open browser and login to twitter
        print("Booting browser...")
        browser = 
        print("For script to work correctly, browser must remain in focus.")
        print("Logging in to twitter...")
        browser.get("https://twitter.com/login")
        # wait till login page loaded
        sleep(2)
        browser.find_element_by_css_selector(".js-username-field").send_keys(cred_lines[4])
        browser.find_element_by_css_selector(".js-password-field").send_keys(cred_lines[5])
        browser.find_element_by_css_selector("#page-container > div > div.signin-wrapper > form > div.clearfix > button").click()


def buildDumpLine(tweet):
    return (tweet.created_at.strftime("%b%d %H:%M")
                + "TWT_ID" + str(tweet.id)
                + "SCRN_NAME" + tweet.user.screen_name
                + "TWT_TXT" + tweet.text.replace("\n", "") + "\n")

def parseDumpLine(dl):
    # parse scrape dump file, separate tweet ids from screen names
    try:
        a1 = dl.split('TWT_ID')
        a2 = a1[1].split('SCRN_NAME')
        a3 = a2[1].split('TWT_TXT')
        # [time, twt_id, scrn_name, twt_txt]
        return [a1[0], a2[0], a3[0], a3[1]]
    except IndexError:
        raise IndexError

# continuously scrape for tweets matching all queries
def scrapeTwitter(con):

    def report_scrapes(i, k):
            log(("Scraped: {total} tweets ({new} new) found with: {query}\n".format(
            total=str(i),
            new=str(k),
            query=query.replace("\n", ""))))

    print("Scraping...")

    for query in q_lines:
        c = None
        if eng:
            c = tweepy.Cursor(api.search, q=query, lang='en').items()
        else:
            c = tweepy.Cursor(api.search, q=query).items()
        i = 0 # total tweets scraped
        k = 0 # new tweets scraped
        while True:
            try:
                # prompt user to continue scraping after 50 results
                if (not con and i%51 == 50):
                    query_trunc = query[:20] + (query[20:] and '..')
                    keep_going = input("{num} results scraped for {srch}, keep going? (Y/n):".format(num=str(i), srch=query_trunc))
                    if (keep_going != "Y"):
                        raise StopIteration()
                # process next tweet
                k += processTweet(c.next(), pro, fol, dm)
                i += 1
            except tweepy.TweepError as e:
                ret_code = handleTweepyError(e, None)
                if ret_code is 2: # HTTPError returned from query, move onto next query
                    break

                report_scrapes(i, k)
                log("Reached API window limit: taking 15min smoke break..." + e.reason)
                # wait for next request window to continue
                wait(60 * 15, 60 * 15 + 1)
                continue
            except StopIteration:
                report_scrapes(i, k)
                break


def argument_handler():
    parser = argparse.ArgumentParser(description="Beep, boop.. I'm gpt4btc - a nostr bot!")

    # Nostr arguments
    # group_scrape = parser.add_argument_group('query')
    # group_scrape.add_argument('-s', '--scrape', action='store_true', dest='n_scr', help='scrape 50 results')
    # group_scrape.add_argument('-c', '--continuous', action='store_true', dest='n_con', help='scrape continuously')

    # promote_browser = parser.add_argument_group('browser')
    # promote_browser.add_argument('-b', '--browser', action='store_true', dest='n_bro', help='reply to all scraped results')

    return parser.parse_args()


# get command line arguments and execute appropriate functions
def main(argv):
    # for logging purposes
    start_time = datetime.now()

    count_reply = 0

    # deal with passed in arguments 
    args = argument_handler()

    def report_job_status():
        # report how many actions performed
        log("Replied to {rep} notes.".format(rep=str(count_reply)))

        log("Total run time: " + str(datetime.now() - start_time))

    # catch SIGINTs and KeyboardInterrupts
    def signal_handler(signal, frame):
        log("Current job terminated: received KeyboardInterrupt kill signal.")
        report_job_status()
        sys.exit(0)
    
    # set SIGNINT listener to catch kill signals
    signal.signal(signal.SIGINT, signal_handler)

    executed = 0 # catches any command/args that fall through below tree

    # get authentication credentials and api
    authNostr(args.n_bro)

    # get scrape dump lines
    f = open(path_scrp_dmp, "r")
    scrp_lines = f.readlines()
    f.close()


    for i in range(len(scrp_lines)):
        try:
            pd = parseDumpLine(scrp_lines[i])
        except IndexError:
            log("Error parsing dump line {ln}: check for validity.".format(ln=str(i + 1)))

        # ignore lines beginning with '-'
        if pd[0][0] == '-':
            continue

        twt_id = pd[1]
        scrn_name = pd[2]

        if args.t_bro:
            tweet_url = 'https://twitter.com/' + scrn_name + '/status/' + twt_id
            #print('Loading ' + tweet_url + '...')
            # Retrieve tweet page.
            browser.get(tweet_url)
            try:
                reply_form_id = "tweet-box-reply-to-" + twt_id
                reply_form = browser.find_element_by_id(reply_form_id)
                #reply_form = browser.find_element_by_css_selector("div[id*=tweet-box-reply-to-]") # id contains string
            except:
                print('No browser element found with id=' + reply_form_id)

            # favorite
            skipWait = False
            try:
                # will throw exception if already favorited because button not clickable
                browser.find_element_by_css_selector("button.js-actionFavorite:nth-child(1)").click()
                log("Favorited " + scrn_name)

                # follow, if not already; don't follow retweeters because already favorited original tweet
                friends = api.get_user(scrn_name).following
                if not friends:
                    try:
                        browser.find_element_by_css_selector("button.EdgeButton--medium:nth-child(1)").click()
                    except:
                        log('Browser problem following ' + scrn_name)

                    log("Followed: " + scrn_name)
                    count_follow += 1
                else:
                    log("Already following: " + scrn_name)

                # reply; don't reply to rewetweeters because original tweet already favorited
                try:
                    reply_form.click()
                    sleep(1)
                    reply_form.send_keys(getRandPromo())
                    browser.find_element_by_css_selector(".is-reply > div:nth-child(3) > div:nth-child(2) > button:nth-child(2)").click()
                    log("Replied to " + scrn_name)
                    count_reply += 1
                except:
                    log('Browser problem replying to ' + twt_id)
                    skipWait = True
            except:
                log('Already favorited and replied to ' + twt_id)
                skipWait = True

            # prefix all processed scape dump lines with '-'
            scrp_lines[i] = '-' + scrp_lines[i]
            f = open(path_scrp_dmp, "w")
            f.writelines(scrp_lines)
            f.close()

            # only wait if successfully promoted to
            if not skipWait:
                wait(60, 90)

        elif args.t_pro:
            ret_code = replyToTweet(twt_id, scrn_name)

            if ret_code <= 1: # minor isolated error returned, increment/decrement reply count and continue
                count_reply += ret_code
            elif ret_code is 2: # automation detected
                # wait for next 15m window to throw anti-spam bots off the scent
                wait(900, 1000)
            elif ret_code is 3: # serious error returned, terminate activity
                report_job_status()
                sys.exit(1)

            # prefix spammed scape dump lines with '-'
            scrp_lines[i] = '-' + scrp_lines[i]
            f = open(path_scrp_dmp, "w")
            f.writelines(scrp_lines)
            f.close()

    # close browser if open
    if args.n_bro:
        browser.quit()

    log("Job completed.")
    report_job_status()

    executed = 1



# so main() isn't executed if file is imported
if __name__ == "__main__":
    # remove first script name argument
    main(sys.argv[1:])

