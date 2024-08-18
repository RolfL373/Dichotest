from flask import Flask, render_template, request, redirect, url_for,send_file, session
from flask_bootstrap import Bootstrap5
import datetime
import csv
import os
from io import BytesIO, TextIOWrapper

app = Flask(__name__)
app.secret_key='1234'
Bootstrap5(app)

#Sound files, ordered alphabetically
sound_files = ['bal_dalle.wav', 'bal_gale.wav', 'bal.wav','bar_gare.wav','bar_tard.wav',
               'bar.wav','base.wav','basse_casse.wav','basse_passe.wav', 'basse.wav',
               'cage.wav','caille.wav', 'cale.wav', 'car_dard.wav', 'car_tard.wav',
               'car.wav','case_gaz.wav','case.wav','casse_basse.wav','casse_passe.wav',
               'casse.wav','dalle_bal.wav','dalle_gale.wav','dalle.wav','dard_car.wav',
               'dard_par.wav','dard_tard.wav','dard.wav','gage_page.wav','gage.wav',
               'gale_bal.wav','gale_dalle.wav','gale.wav','gare_bar.wav','gare_tard.wav',
               'gare.wav','gaz_case.wav','gaz.wav','page_gage.wav','page.wav',
               'paille_taille.wav','paille.wav','par_dard.wav','par.wav','passe_basse.wav',
               'passe_casse.wav','passe.wav','taille_paille.wav','taille.wav','tard_bar.wav',
               'tard_car.wav','tard_dard.wav','tard_gare.wav','tard.wav','tasse.wav'
               ]
#Index array for 'Training', pointing to all sound files with a single sound
tr_index= [2,5,6,9,10,11,12,15,17,20,23,27,29,32,35,37,39,41,43,46,48,53,54]

#Index array for 4x36=144 'Dichotomic' sound files
di_index = [44,16,38,50,42,16,4,45,52,44,22,51,18,47,3,51,21,13,49,19,36,25,14,28,26,0,34,8,24,33,36,40,7,26,31,8,
            8,36,28,14,25,36,49,19,34,8,31,26,7,40,33,26,0,24,4,45,16,42,50,38,51,21,52,44,13,3,16,47,18,51,22,44,
            16,51,18,50,44,21,38,51,3,45,4,13,22,42,16,47,44,52,36,49,19,33,26,28,0,14,7,34,8,40,36,25,31,24,8,26,
            36,26,7,14,8,0,28,26,33,19,49,24,31,25,36,40,8,34,16,4,45,3,51,38,21,50,18,52,44,47,16,42,22,13,44,51]

#Client output to CSV file - start with header
client_header=["INDEX","BLOC","STIMULUS","REPONSE"]

@app.route('/')
def home():
    return render_template("index.html")


@app.route("/register", methods=['GET', 'POST'])
def register():
    if request.method == "POST":
        # Get the current date and time
        x = datetime.datetime.now()

        # Extract the last two digits of the year, month, and day
        yy = x.strftime("%y")  # Last two digits of the year
        mm = x.strftime("%m")  # Month
        dd = x.strftime("%d")  # Day

        # Get the data from the form
        data = request.form
        last_name = data["last_name"]
        birth_date = data["birthDate"]

        # Format the birth date as DDMMYYYY
        birth_date_formatted = datetime.datetime.strptime(birth_date, "%d/%m/%Y").strftime("%d%m%Y")

        # Construct the filename with current date, last name, and birth date
        filename = f"{yy}{mm}{dd}_{last_name}_{birth_date_formatted}.csv"

        # Store the filename in the session
        session['filename'] = filename

        # Check if the file already exists and delete it
        if os.path.exists(filename):
            os.remove(filename)

        # Create and initialize a new file with the header
        with open(filename, 'w', newline='') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(client_header)  # Write the header to the new file

        return redirect(url_for("home"))
    return render_template("register.html")

@app.route('/training')
def training():
    index = 0
    return render_template('training.html', audio_file=sound_files[tr_index[index]], next_index=index)

@app.route('/play_training')
def play_training():
    index = int(request.args.get('index', 0))
    if index >= len(tr_index):
        index = 0  # Reset the index if it goes out of bounds
    return render_template('training.html', audio_file=sound_files[tr_index[index]], next_index=index)

@app.route('/dicho_test')
def dicho_test():
    index=0
    return render_template('dicho_test.html', audio_file=sound_files[di_index[index]], next_index=index)

@app.route('/play_dicho',methods=['GET', 'POST'])
def play_dicho():

    index = int(request.args.get('index', 0))
    if index >= len(di_index):
        index = 0  # Reset the index if it goes out of bounds

    if request.method == "POST":
        data = request.form
        choice = data.get("option")
        choice_map = {"Right": "D", "Left": "G"}
        c = choice_map.get(choice, choice)  # Default to choice if not in choice_map

        bloc=int(index/36)+1
        stimulus=sound_files[di_index[index]].split(".")[0]
        c_data = [str(index+1),f"bloc "+str(bloc), str(stimulus), c]

        # Retrieve the filename from the session
        filename = session.get('filename', 'client_data.csv')  # Fallback to 'client_data.csv' if not found

        # Read the existing CSV file and check for the current index
        existing_data = []
        found = False
        with open(filename, 'r', newline='') as csvfile:
            reader = csv.reader(csvfile)
            for row in reader:
                if row[0] == str(index + 1):
                    # Replace the existing record with the new data
                    existing_data.append(c_data)
                    found = True
                else:
                    existing_data.append(row)

        # If the current index wasn't found in the file, append it
        if not found:
            existing_data.append(c_data)

        # Write the updated data back to the file
        with open(filename, 'w', newline='') as csvfile:
            writer = csv.writer(csvfile)
            for row in existing_data:
                writer.writerow(row)

        return redirect(url_for("play_dicho", index=index+1))
    return render_template('dicho_test.html', audio_file=sound_files[di_index[index]], next_index=index)

@app.route('/download_csv',methods=['GET'])
def download_csv():
    output = BytesIO()
    wrapper = TextIOWrapper(output, 'utf-8', newline='')
    writer = csv.writer(wrapper)

    # Retrieve the filename from the session
    filename = session.get('filename', 'client_data.csv')  # Fallback to 'client_data.csv' if not found

    # Read the data from the CSV file and write it to the output stream
    with open(filename, 'r', newline='') as csvfile:
        reader = csv.reader(csvfile)
        for row in reader:
            writer.writerow(row)

    wrapper.flush()
    output.seek(0)
    wrapper.detach()

    return send_file(output, mimetype='text/csv', download_name=filename, as_attachment=True)


@app.route("/about")
def about():
    return render_template("about.html")

if __name__ == "__main__":
    app.run(debug=False)