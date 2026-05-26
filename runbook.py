#! python3
# runbook
# Purpose: A centralized reporting databse for my homelab and other tech related projects

import sys
from datetime import datetime
import textwrap
import json
import os
from git import Repo
from dotenv import load_dotenv
import subprocess
import time
import sqlite3
import math

# Global Constants
load_dotenv()
localPath = os.path.dirname(os.path.abspath(__file__))
entriesFolder = f'{localPath}/entries'
#configFolder = f'{localPath}/config' - Might add a function to look at files in a config folder later 
databaseFile = f'{localPath}/data.json'
logFile = f'{localPath}/log.txt'
gitRepo = f'{localPath}/.git'
repoUrl = os.getenv("REPO_ADDRESS") 
conn = sqlite3.connect(f'{localPath}/runbook.db')
deviceValues = ['hostname', 'mac', 'vendor', 'ip', 'vlan', 'os', 'location', 'notes', 'confidence'] 

# Logging Functions
def addToLog(logText):
    currentTime = datetime.now()
    logText = f'{logText} - {currentTime}\n'
    if os.path.exists(logFile) and os.path.getsize(logFile) > 1_000_000:
        with open(logFile, 'w') as file:
            file.write('Log truncated...\n')
    with open(f"{logFile}", "a") as file:
            file.write(logText)


# Network check functions
def accessTailscale():
    try:
        subprocess.run(os.getenv("UPCOMMAND", ""), timeout=15)
        return True
    except Exception as e:
        addToLog(str(e))
        return False

def disconnectTailscale():
    try:
        subprocess.run(os.getenv("DOWNCOMMAND", ""), timeout=15)
        return True
    except Exception as e:
        addToLog(str(e))
        return False

# Git functions
def gitPull():
    try:
        repo = Repo(localPath)
        repo.remotes.origin.pull(kill_after_timeout=15)
        return True
    except Exception as e:
        addToLog(str(e))
        return False 

def gitPush():
    commitMessage = ((datetime.now()).strftime('%Y%m%d%H%M%S')) 
    try:
        repo = Repo(localPath)
        repo.git.add(update=True)
        repo.index.commit(commitMessage)
        origin = repo.remote(name='origin')
        origin.push(kill_after_timeout=5)
    except Exception as e:
        addToLog(str(e))
        print('Some error occured while pushing the code.')

# Startup Functions
def initiate():
    createTables()
    if not os.path.exists(databaseFile):
        with open(databaseFile, 'w') as file:
            file.write("{}")
    os.makedirs(entriesFolder, exist_ok=True)
    if not os.path.exists(gitRepo):
       repo = Repo.init(localPath)
       repo.create_remote('origin', repoUrl)
    if not os.path.exists(logFile):
        with open(logFile, 'w') as file:
            file.write('Begin log...\n')
    return gitPull()

def createTables():
    createDeviceTable = '''
    CREATE TABLE IF NOT EXISTS devices(
                                        id INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL, --Primary Key
                                        hostname TEXT,
                                        mac TEXT,
                                        vendor TEXT,
                                        ip TEXT,
                                        vlan TEXT,
                                        os TEXT,
                                        location TEXT,
                                        notes TEXT,
                                        confidence INTEGER,
                                        added TEXT 

                                        ) STRICT;
                                                                                                     '''
    createConfigTable = '''
    CREATE TABLE IF NOT EXISTS configs(
                                        id INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL, --Primary Key
                                        title TEXT,
                                        hostname TEXT,
                                        os TEXT,
                                        tags TEXT,
                                        context TEXT,
                                        dependencies TEXT,
                                        config TEXT,
                                        refs TEXT,
                                        added TEXT 

                                        ) STRICT;
                                                                                                     '''

    createIncidentTable = '''
    CREATE TABLE IF NOT EXISTS incidents(
                                        id INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL, --Primary Key
                                        title TEXT,
                                        status TEXT,
                                        hostname TEXT,
                                        os TEXT,
                                        tags TEXT,
                                        symptoms TEXT,
                                        cause TEXT,
                                        fix TEXT,
                                        refs TEXT,
                                        added TEXT 

                                        ) STRICT;
                                                                                                     '''
   
    cursor = conn.cursor()
    cursor.execute(createDeviceTable)
    cursor.execute(createConfigTable)
    cursor.execute(createIncidentTable)
    conn.commit()

# Search and read
def paginate(items, pageSize, pageNumber):
    startIndex = (pageNumber - 1) * pageSize
    endIndex = startIndex + pageSize
    return items[startIndex:endIndex]

def searchByTags(cursor, table):
    tagQuery = input('What tag would you like to search for?\n')
    cursor.execute(f'SELECT * FROM {table} WHERE tags LIKE ?', (f'%{tagQuery}%',)) 
    return(cursor.fetchall())

def examineConfig(cursor, configSelection, totalDevices):
     while True:
        if configSelection in range (1,totalDevices+1):
            os.system('clear')
            cursor.execute('SELECT * FROM configs WHERE id = ?', (configSelection,))
            row = cursor.fetchone()
            print(f'''
ID:            {row[0]}
Title:         {row[1]}
Hostname:      {row[2]}
OS:            {row[3]}
Context:       {row[5]}
Dependencies:  {row[6]}
Config:        {row[7]}
References:    {row[8]}
Added:         {row[9]}
''')
            examineSelection = input('\nPress enter to return...\n')
            os.system('clear')
            break
        else:
            break

   
def viewConfigs():
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM configs')
    rows = cursor.fetchall()
    currentPage = 1
    totalDevices = len(rows)
    perPage = 5
    totalPages = math.ceil(totalDevices / perPage)
    while True:
        currentDisplay = paginate(rows, perPage, currentPage)
        for i in currentDisplay:
            print(f'{i[0]}. {i[1]}: {i[5]}')
        print(f'\nCurrent Page: {currentPage}/{totalPages}\n')
        userSelection = input('(N)ext page, (p)revious page, (s)earch by tags, (c)lear search, (r)ead file, or (q)uit?\n')
        if userSelection.lower() == "n":
            os.system('clear')
            if currentPage < totalPages:
                currentPage += 1
        elif userSelection.lower() == "p":
             os.system('clear')
             if currentPage >1:
                 currentPage -= 1
        elif userSelection.lower() == "r":       
            try:
                configSelection =int(input('\nWhich config would you like to view?\n'))
                examineConfig(cursor, configSelection, totalDevices)
            except ValueError:
                print('Please enter a number:\n')
        elif userSelection.lower() == 's':
            rows = searchByTags(cursor, 'configs')
            totalDevices = len(rows)
            totalPages = math.ceil(totalDevices / perPage)
            currentPage = 1
            os.system('clear')
        elif userSelection.lower() == 'c':
            cursor.execute('SELECT * FROM configs')
            rows = cursor.fetchall()
            totalDevices = len(rows)
            totalPages = math.ceil(totalDevices / perPage)
            currentPage = 1
        elif userSelection.lower() == "q":       
             break
        else:
            break

def examineIncident(cursor, incidentSelection, totalDevices):
     while True:
        if incidentSelection in range (1,totalDevices+1):
            os.system('clear')
            cursor.execute('SELECT * FROM incidents WHERE id = ?', (incidentSelection,))
            row = cursor.fetchone()
            print(f'''
ID:            {row[0]}
Title:         {row[1]}
Status:        {row[2]}
Hostname:      {row[3]}
OS:            {row[4]}
Symptoms:      {row[6]}
Cause:         {row[7]}
Fix:           {row[8]}
References:    {row[9]}
Added:         {row[10]}
''')
            examineSelection = input('\nPress enter to return...\n')
            os.system('clear')
            break
        else:
            break

def viewIncidents():
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM incidents')
    rows = cursor.fetchall()
    currentPage = 1
    totalDevices = len(rows)
    perPage = 5
    totalPages = math.ceil(totalDevices / perPage)
    while True:
        currentDisplay = paginate(rows, perPage, currentPage)
        for i in currentDisplay:
            print(f'{i[0]}. {i[1]}: {i[4]}')
        print(f'\nCurrent Page: {currentPage}/{totalPages}\n')
        userSelection = input('(N)ext page, (p)revious page, (s)earch by tags, (c)lear search, (r)ead file, or (q)uit?\n')
        if userSelection.lower() == "n":
            os.system('clear')
            if currentPage < totalPages:
                currentPage += 1
        elif userSelection.lower() == "p":
             os.system('clear')
             if currentPage >1:
                 currentPage -= 1
        elif userSelection.lower() == "r":       
            try:
                incidentSelection =int(input('\nWhich config would you like to view?\n'))
                examineIncident(cursor, incidentSelection, totalDevices)
            except ValueError:
                print('Please enter a number:\n')
        elif userSelection.lower() == 's':
            rows = searchByTags(cursor, 'incidents')
            totalDevices = len(rows)
            totalPages = math.ceil(totalDevices / perPage)
            currentPage = 1
            os.system('clear')
        elif userSelection.lower() == 'c':
            cursor.execute('SELECT * FROM incidents')
            rows = cursor.fetchall()
            totalDevices = len(rows)
            totalPages = math.ceil(totalDevices / perPage)
            currentPage = 1
        elif userSelection.lower() == "q":       
             break
        else:
            break

def editDevice(cursor, row):
   while True:
        valueChange = input('\nWhich value would you like to change? (Enter a blank value to cancel)\n')
        if not valueChange:
           break
        if valueChange.lower() == 'confidence':
             try:
                 updatedValue = int(input('\nWhat should the new value be (0-10)?'))
                 cursor.execute(f'UPDATE devices SET {valueChange} = ? WHERE id = ?', (updatedValue, row[0])) 
                 conn.commit()
                 print('Change made succesfully!')
                 input('Press Enter to continue...')
                 os.system('clear')
                 break

             except ValueError:
                 print('You must enter a number between 0 and 10.')

        elif valueChange.lower() in deviceValues and valueChange.lower():
            updatedValue = input('\nWhat should the new value be? (Enter a blank value to cancel)\n')
            if not updatedValue:
                break
            cursor.execute(f'UPDATE devices SET {valueChange} = ? WHERE id = ?', (updatedValue, row[0])) 
            conn.commit()
            print('Change made succesfully!')
            input('Press Enter to continue...')
            os.system('clear')
            break
        else:
            print('\nPlease choose a value from the list above (i.e. id, hostname, mac, etc.)\n')

def examineDevice(cursor, deviceSelection, totalDevices):
         while True:
            if deviceSelection in range (1,totalDevices+1):
                os.system('clear')
                cursor.execute('SELECT * FROM devices WHERE id = ?', (deviceSelection,))
                row = cursor.fetchone()
                print(f'''
ID:         {row[0]}
Hostname:   {row[1]}
MAC:        {row[2]}
Vendor:     {row[3]}
IP:         {row[4]}
VLAN:       {row[5]}
OS:         {row[6]}
Location:   {row[7]}
Notes:      {row[8]}
Confidence: {row[9]}/10
Added:      {row[10]}
''')
                examineSelection = input('\nWould you like to (e)dit or (r)eturn?\n')
                if examineSelection.lower() == 'e':
                    editDevice(cursor, row)
                else:
                    os.system('clear')
                    break
            else:
                break
   
def viewDevices():
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM devices')
    rows = cursor.fetchall()
    currentPage = 1
    totalDevices = len(rows)
    perPage = 5
    totalPages = math.ceil(totalDevices / perPage)
    while True:
        currentDisplay = paginate(rows, perPage, currentPage)
        for i in currentDisplay:
            print(f'{i[0]}. {i[1]}: {i[4]}')
        print(f'\nCurrent Page: {currentPage}/{totalPages}\n')
        userSelection = input('(N)ext page, (p)revious page, (e)xamine device, or (q)uit?\n')
        if userSelection.lower() == "n":
            os.system('clear')
            if currentPage < totalPages:
                currentPage += 1
        elif userSelection.lower() == "p":
             os.system('clear')
             if currentPage >1:
                 currentPage -= 1
        elif userSelection.lower() == "e":       
            try:
                deviceSelection =int(input('\nWhich device would you like to view?\n'))
                examineDevice(cursor, deviceSelection, totalDevices)
            except ValueError:
                print('Please enter a number:\n')

        elif userSelection.lower() == "q":       
             break
        else:
            break

#Entry types
def describeConfig():
    while True:
        title = input('Enter a title for this configuration:\n')
        print()
        host = input('Which machine are you working on?:\n')
        print()
        osOrDistro = input('What operating system are you working on?:\n')
        print()
        tags = (input('Enter tags for future searching, seperated with a space:\n'))
        print()
        context = input('Why is this configuration necessary?:\n')
        print()
        config = input('Describe the configuraion:\n')
        print()
        dependencies = input('List any necessary dependencies:\n')
        print()
        references = input('What references did you use to address the issue?: \n')
        print()
        currentTime = datetime.now()
        fileTitle = f"{title.replace(' ', '_')}{currentTime.strftime('%Y%m%d%H%M%S')}"
        fileText = textwrap.dedent(f'''{title}
        {currentTime}

        Host: {host}
        OS or Distro: {osOrDistro}
        Configuration Purpose: {context}
        Dependencies: {dependencies}
        
        Configuration: {config}        

        References: {references}''').lstrip()

        print('Your entry will look like this:\n')
        print(fileText)
        print()
        acceptWrite = (input('Would you like to (w)rite this file, (s)tart over, or (q)uit?: ')).lower()
        if acceptWrite == 'w':
            cursor = conn.cursor()
            cursor.execute('''INSERT INTO configs
                (title, hostname, os, tags, context, dependencies, config, refs, added)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)''',
            (title, host, osOrDistro, tags, context, dependencies, config, references, currentTime.isoformat()))
            conn.commit()
            print('Config added successfully')
            gitPush()
            break
        elif acceptWrite =='q':
            break
        
def incidentReport():
    while True:
        title = input('Enter a title for this incident report:\n')
        print()
        host = input('Which machine(s) did the incident impact?:\n')
        print()
        osOrDistro = input('What operating system(s) did the incident occur on?:\n') 
        print()
        tags = (input('Enter tags for future searching, seperated with a space:\n'))
        print()
        symptoms = input('What symptoms alerted you to the incident?:\n')
        print()
        root_cause = input('What did the symptoms indicate was the root cause of the incident?:\n')
        print()
        fix = input('Write out the exact steps you have taken while addressing the incident:\n')
        print()
        status = input('Do you consider this incident resolved, worked around, or still open?:\n')
        print()
        references = input('What references did you use to address the issue?: \n')
        print()
        currentTime = datetime.now()
        fileText = textwrap.dedent(f'''{title}
        {currentTime}
        
        Status: {status}

        Host: {host}
        OS or Distro: {osOrDistro}
        Symptoms: {symptoms}
        Root Cause: {root_cause}

        Steps Taken: {fix}

        References: {references}''').lstrip()
       
        os.system('clear')
        print('Your entry will look like this:\n')
        print(fileText)
        print()
        acceptWrite = (input('Would you like to (w)rite this file, (s)tart over, or (q)uit?: ')).lower()
        if acceptWrite == 'w':
            cursor = conn.cursor()
            cursor.execute('''INSERT INTO incidents
                (title, status, hostname, os, tags, symptoms, cause, fix, refs, added)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
            (title, status, host, osOrDistro, tags, symptoms, root_cause, fix, references, currentTime.isoformat()))
            conn.commit()
            print('Incident reported successfully')
            gitPush()
            break

        elif acceptWrite =='q':
            break
        
def addDevice():
    while True:
        hostname = input('What is the hostname for this device?:\n')
        print()
        mac = input('What is the MAC address for this device?:\n')
        print()
        vendor = input('Who is the vendor for this device?:\n')
        print()
        ipAddress = input('Enter the static IP for this device. If dynamic, type "dynamic":\n')
        print()
        deviceVlan = input('What VLAN is this device associated with?: \n')
        print()
        deviceOs = input('What is the operating system for this device?:\n')
        print()
        location = input('Where is this device located?:\n')
        print()
        notes = input('Enter any notes for this device:\n')
        print()
        while True:
            try:
                confidence = int(input('How confident are you about the identity of this device (0-10)?:\n'))
                break
            except ValueError:
                print('Please enter a number between 0 and 10.\n')
        print()
        currentTime = datetime.now()
        print(f'''
Device entry will look like this:

Hostname: {hostname}
MAC: {mac}
Vendor: {vendor}
IP Address: {ipAddress}
Associated VLAN: {deviceVlan}
OS: {deviceOs}
Location: {location}
Notes {notes}
Confidence: {confidence}/10
Added: {currentTime}
              ''')
        print()
        acceptWrite = (input('Would you like to (w)rite this entry, (s)tart over, or (q)uit?: ')).lower()
        if acceptWrite == 'w':
            cursor = conn.cursor()
            cursor.execute('''INSERT INTO devices
                (hostname, mac, vendor, ip, vlan, os, location, notes, confidence, added)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
            (hostname, mac, vendor, ipAddress, deviceVlan, deviceOs, location, notes, confidence, currentTime.isoformat()))
            conn.commit()
            print('Device added successfully.')
            break
        elif acceptWrite =='q':
            break
 

# Main program loop
def main():
    print("runbook is initiating...")
    print("Syncing...")
    syncedUp = initiate()
    if not syncedUp:
        print("Sync failed. Trying Tailscale...")
        tailscaleStatus = accessTailscale()
        if tailscaleStatus:
            print("Tailscale connected. Reattempting sync...")
            syncedUp = initiate()
            if not syncedUp:
                print("Sync failed. Proceeding without sync.")
                time.sleep(2)
            else:
                print("Sync successful.")
                time.sleep(2)
        else:
            print("Tailscale not connected. Proceeding without sync.")
            time.sleep(2)
    else:
        tailscaleStatus = False
    while True:
        os.system('clear')
        print('Welcome, Administrator')
        print()
        if syncedUp:
            print('Remote sync: OK')
        else:
            print('Remote sync: unavailabe')
        print()
        userAction = input('''Choose an option:
        Incidents
        ** 1. Write an incident report
        ** 2. View all incident reports

        Configs
        ** 3. Describe a configuration
        ** 4. View all configurations

        Devices
        ** 5. Add a new device
        ** 6. Explore device database

        Options
        ** Retry (g)it sync
        ** (Q)uit

        > ''')
        if userAction.lower() == 'q':
            os.system('clear')
            if tailscaleStatus:
                disconnectTailscale()
            sys.exit()
        elif userAction.lower() == '3':
            os.system('clear')
            describeConfig()
        elif userAction.lower() == '1':
            os.system('clear')
            incidentReport()
        elif userAction.lower() == '2':
            os.system('clear')
            viewIncidents()
        elif userAction.lower() == '4':
            os.system('clear')
            viewConfigs()
        elif userAction.lower() == '5':
            os.system('clear')
            addDevice()
        elif userAction.lower() == '6':
            os.system('clear')
            viewDevices()
        elif userAction.lower() == 'g':
            syncedUp = initiate()

if __name__ == "__main__":
    main()
