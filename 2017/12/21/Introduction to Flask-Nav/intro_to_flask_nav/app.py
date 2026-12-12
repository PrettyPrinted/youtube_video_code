from flask import Flask, render_template
from flask_nav import Nav 
from flask_nav.elements import Navbar, Subgroup, View, Link, Text, Separator

app = Flask(__name__)
nav = Nav(app)

nav.register_element('my_navbar', Navbar(
    'thenav',
    View('Home Page', 'index'),
    View('Item One', 'item', item=1),
    Link('Google', 'https://www.google.com'),
    Separator(),
    Text('Here is some text.'),
    Subgroup('Extras',
        Link('yahoo', 'https://www.yahoo.com'),
        View('Index', 'index'))
    ))

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/items/<item>')
def item(item):
    return '<h1>THE ITEM PAGE!!! THE ITEM IS: {}.'.format(item)

if __name__ == '__main__':
    app.run(debug=True)