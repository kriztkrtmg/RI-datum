import sys
import logging

class SGException(Exception):
    '''Raise if anything is wrong '''
    def __init__(self, message, scope, *args, error=Exception):
        self.message = message
        self.scope = scope
        self.error = error
        super(SGException, self).__init__(message, scope, *args)

logging.basicConfig(stream=sys.stdout,
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                    datefmt='%d-%b-%y %H:%M:%S',
                    level=logging.INFO)
logger = logging.getLogger(__name__)
logger.info('Logger Setup Completed')

STATE_CODE_MAPPER = {
    "AL" : "Alabama",
	"AK" : "Alaska",
	"AS" : "American Samoa",
	"AZ" : "Arizona",
	"AR" : "Arkansas",
	"CA" : "California",
	"CO" : "Colorado",
	"CT" : "Connecticut",
	"DE" : "Delaware",
	"DC" : "District Of Columbia",
	"FM" : "Federated States Of Micronesia",
	"FL" : "Florida",
	"GA" : "Georgia",
	"GU" : "Guam",
	"HI" : "Hawaii",
	"ID" : "Idaho",
	"IL" : "Illinois",
	"IN" : "Indiana",
	"IA" : "Iowa",
	"KS" : "Kansas",
	"KY" : "Kentucky",
	"LA" : "Louisiana",
	"ME" : "Maine",
	"MH" : "Marshall Islands",
	"MD" : "Maryland",
	"MA" : "Massachusetts",
	"MI" : "Michigan",
	"MN" : "Minnesota",
	"MS" : "Mississippi",
	"MO" : "Missouri",
	"MT" : "Montana",
	"NE" : "Nebraska",
	"NV" : "Nevada",
	"NH" : "New Hampshire",
	"NJ" : "New Jersey",
	"NM" : "New Mexico",
	"NY" : "New York",
	"NC" : "North Carolina",
	"ND" : "North Dakota",
	"MP" : "Northern Mariana Islands",
	"OH" : "Ohio",
	"OK" : "Oklahoma",
	"OR" : "Oregon",
	"PW" : "Palau",
	"PA" : "Pennsylvania",
	"PR" : "Puerto Rico",
	"RI" : "Rhode Island",
	"SC" : "South Carolina",
	"SD" : "South Dakota",
	"TN" : "Tennessee",
	"TX" : "Texas",
	"UT" : "Utah",
	"VT" : "Vermont",
	"VI" : "Virgin Islands",
	"VA" : "Virginia",
	"WA" : "Washington",
	"WV" : "West Virginia",
	"WI" : "Wisconsin",
	"WY" : "Wyoming"
}
