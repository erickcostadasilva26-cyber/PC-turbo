# -*- coding: utf-8 -*-
"""Componentes visuais: cartões, botões, ícones de traço, menu lateral, rolagem."""
from .core import *  # noqa: F401,F403
from .system import *  # noqa: F401,F403
from .tasks import *  # noqa: F401,F403
from .diagnostics import *  # noqa: F401,F403
from .inventory import *  # noqa: F401,F403
from .theme import *  # noqa: F401,F403

ICON_DATA = {
    'desempenho': "iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAAFL0lEQVR42u2Wa1CUVRjH/+d9d99d9iILcgkWwYIVMiQc5JKgiSkmEBLiipOXSiu1nHGmsWnS0cxmRK3G6UtZztiHtIipcBpMRVTwAgwOkeYYg+MIclGQm8qyl/ecpw+s1idZAr75/3I+nHOe53du//MAT+S7NN72bVukv0hJCFXTEsN5+6XNP6xflXQjJdFKqc+H89kpkWqgRacCWOdLUOZrdiIwux3SqeNKw5XSwgRrlIWTPkBmk/wAlwrh5mA6GXc6B2ju0hL09LscvX092QCqHxdX8jG/zBiotBQvLV34TILVFiBUVSND1kDcd3Hh5iS4ADPpsX1fJTOZo1G0xG5UtErZSIGl0ZyBxNimdwufBTgJ+BmGt4VBFkRMnqTHnxeu45cTHZifnkbd3V3ggp8aDwAJAFeA2HnJYYsSE0OJO5lGVhQA9O/5yBI+2nMa02OTyKBTUHnhTB/nfPN4AcANvPOe/TktdDInneFRJ+cCmgAjfj/aiLrLTmS+kCpq6mul3v7evQA6xgrAAKgALLYo/1U5L0YCgyRLej1Aw6tnkgTV4cK2L84jPSVDOAYfSBcbalrCwsK+3LFjhzRWANnbrliXHxekTPbjHlnHGBuepqoCcqARBw/V4PZdI1IS4unsxSrmGHJs7ezsdOzcuXNsAETgywDZYtZtXJNrA4Y4kw0GgASICLJOg/72Puw90ICseZm8vaNd/uNqYx0RHfHCq2MCYAxUCmTmZ06ND51iFk63LAk2vCmCEySLAbv3n4akDYdtyhR26lwluOBbGGPk88saaYDRoNm4a0MSIcBI+sgQaMwKhCBoTDo0N9xESXkHivLy+N/Xm6Tmm9cPAjjnXT33yWBG6I8KMOu+0ikSTlY0S1U1bexB3xBs0YGQjAq27arA2dpuDA0OorruPFO5qxJAhTcujRkgJibGeau9K/pSExKYfobn2Jlb8q0bTVid9zT4PSemxUUgLcGC2RmTWHSEgVfXtWUAMAM47ivEYwF6e3t5FHBsSEvZEWEhET393WL7WhuLiw2GgB4h4RbMmBODqZNN+GDXaSkjNdtj0CsZnV237wCo9wVipDsgtQDO+w8GF1dUVa4nV4fj5TlTAZcgKAoEAT0372JW1tcwmeORnpSM4MAQAEjz9bMbCUB4v+EuvV5/bUV2nFEfbOBu0jKmaMFBeHXl9/AzxaFg0QK1pr5Ge7zqRHVUVNT6hxY+HlZMAOB2ubasXBzN4BEEPwNkg4Llbx5GZ28QinJz+F/XrmrKTh696u/vn9/S0uL0zqOxAjxchTU1Pnh+YnwQPA6Slacs2LCpBHWXGdYUFvDW1la5tPzndpXznIGBgb7RvALJx377azk2A3SyqrUGs08+LsdPx3rwhr2Q9/X0yYeP/njP4XTkAmgZjQf4ZMUAmMWkrFoyNxLwN7ED39bis2+a8Lp9Gek1ermkvNQ5cH+gAECj9774nNwnK9ZokJSZHD4zYpaVfj3SKL+/ux6rC+08wOhPbZ1ttd293TMBVHpjqZgA7b/43RK6XFboMRqMtGb5Wir+8FP3jNh4AlDgHaNMVCVsmhkX1NpctozCJpt5QW4R7dta7E5JTCYAxd4x2gmrwyVJKlqXP41mTQ/mmXNz6fNtezzzZ2cSgEP/cVI2YQCyJJ23mBUxLyOL79ta7MlbkEsAyolIGq/kj72EXIi46OhEtjD9RdFwpVHzW2V5fWhoqB3skckQJlhzrGHWgVey8kir0V4DEPJ/yvmx6i0AtwFM87GGeKJR6R93vQyWkiw8tQAAAABJRU5ErkJggg==",
    'jogos': "iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAAFnUlEQVR42u1WTWycVxU9973vmxkbN3FCnDh2g+vUaRpVMUKjRmoaNEmBTROJ8uNIBFEkVKlCQkhZdAlUkSKxgCzYUFZlgYrKqGqKQAqCRQ0S0BgnYPwTt6mT4DSOk4xdZ2bsmfnePZfFzNQ244iyxld6m0/vu+e8++459wGbsRn/7yEbfRwaGvL5fF5zuS8+Yj71okCOi6BfqRkzAGaycTYxEUPkUIHJNYX7rWjtZ8PDb11v5vyvBJobD+ee+7YTfyby0Y5qtYIkSZDJpB94EmskCypYrsaIU4aOjEGV92j6/T8Pn//pRiT8RuBPPX3ibCpO/9Co7eVySbt27pD+/k/J/PzdOooBZoSZfbQEhiQIOjsq+Naxd7HNV21qLsPYsyPy6eM9Pf2p3104/4ehoSE/OTlpLQSa4IeOHB+K4/RPqCGp1WpuV3eXO3fujHzt1HMoFsu4NDqGTFsaylUCMMAJUa54vPyNv+Oruffxua778pdrO9y/ltLmpRZ8lDra/fDeyd9fOD++loRrEsjn88xmT7RD+WPVxFZWVvzi4qL09T2MXbu6UCqWMDh4ACEEFIslUBU0woyoUVEiUTZDOXEABEpBUk5g1UR0ueZDSAxqP8pmT7Tn83lueAU9/f3PxlHqxXKpxP379/kfvPwSnjr8JKLII0kSxKkIRz57CFu3bsHExBV45xDMsMUBL30iwjOo4eeT23Dzfjte/9NujDyyH23P98OqFL2+xCiT2kYmI3MfvH+liRmtJUDlUXhYpVq15795Esdyh3Fr/g6SJIGGgLZMBnv7+/Doo324ePESZq/PYiVO4Stphy9QUaqU8K5GOPfrXnR1Rmj/bh8s5SGf3wP7Z8EY1Cg8CuCtJqZb18lqA6pBAMjIyGUsfPghNASEEBBUUUsSKBUTE9O4e68AcQJviolqDdeWSvigWMFUbRm9ex5COxLo6G24MmFTi+BKVWgUUxt4kAxlMPvMZe/9p6mBSrrent04/PQhnDr1ZSS1BFevXsOrr/4Sc3PzKBZLiOMIMKAKYA8ALpegx76Ex09+B4XpGVz9xffArQq7UwESpYtjp5r8Y2z07c80lLtagYMHj3QatVs1gGYSeY+pqWmMXLwE7z22dm7BrbnbuDhyCeXlMnzkoFSoESkjZgW4IYaeJ58FUx3I7BtEauc+JNNzMCUoENUAo3UfPHiks6UJt3f3DghwGgYHo5BEW1sGhcICCguLuH37Dn71+nkEDXDOgSRgBjSk6A1wmqBSXEK8+wkUxv6Gwjt5IPaNfZS6bJkJ0Nfuzd+8s74JJeqDIKJp3dQMoNXV8uabvwFJZDJpi6IYIYSmH61tYSBOozD2NhanR8RCBYBAfAQzNi/bRFwEoA/A+DoCxjBgzoOqhIj/yF8BtLe3AQDNzFmDlG3oxwaJ02CoEuJdPa+uerUZnRdvxECLDKn6mEDqp/6PWUOqifPOSAC2AIPUa7RuGDS+yXbnnCPVWmeNASSo+lirDxj30RRmlLX/mRmd805DmBLBKU/MOuet5KJ1BDo0CFVFne0Jga855w6QShFZI3UTmgLG1goo2e/qgLJaYDNAjAwVWnJyZmps/GOM+MLexwdPgvGIGWIzGiCyOrAVJPe2GJEZe5UKmgqt7vMkFSI+IU/PXBkbz2azcaOsD1zZbDaeuTI2npCnIeJJKo2o51RRKszY00KA5LIZjfUANSTiXBRC9Y0b05dfQS4XjY6OJs12etAaHR1NkMtFN6YvvxJC9Q1xLqKGhCRIsoGx0koA4awZxMwcSUBcHELtPdTcCwAchof5sd9Z9b0ONfdCCLX3IC5mfXw7MwhhZ1uM6P7C3b8+tGV7GcATBjgD/0jj12evj99qlJf/w1PPAMjS0vxKR+cnLxjsAAw7zeyeaThzc2bi3OZreDM2oxn/Bk05hqen/vzDAAAAAElFTkSuQmCC",
    'rede': "iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAAHp0lEQVR42u2Xa4xdVRXHf2vtc+6dR2eGypSZKY1THoppSyFQ3tLaAkkNr4B2YkIgFomN4YvRTxVxClH6ycTEFJFEUGMTU4IGKCGE0loQGNSRtkzH0g6FKS1gKKW9d+6d+zh7LT/cO3RgRkC/6k5uss6+5/zX2mv918p/w//6kk/8110RsaadhCrXkNkNblwK2k+0LgCCnkAYF2EIeCLuG36GZcvqMzD+o+UeABh0TQvZHUnRX0kn3NOae1pyT4+7p8es8Tve3Ku5pxPuSdFfSQt+B4OuH8H6zBnY4QkrJUsP+bnJKfzS27mMSaBkjmDTvvaGg2k4jtKuQitIkZeyCuvqvfLqFOanB9B8sfWwX69z2ExKBwXLEPRDd6kG8iDNc3kEqkDdIiAI4BidmpBRtCK3TC6QJ2YLQmakXSR2vOnXSSePkaFes4hKwD1KmwbJgx23As5rLvpuE6QHsXO0S7u8Cl62iEjAPEpOAwnmBW4sLpStUz5mBtAky+ferCyytvxfxGjzmjkiCu56ioqX2B2VjZ5nW7FL3p8ee8cJP1XKXB2E9dLGeXbCHERwN8mpuFLWjIuOzZd/TCemzkg/6W+SQLtOmgVDA25JXoUigx/0yvltx9neepQE4NRx33LquG8BaD1K0lZk+we9cr5OMJjkVQJuwVCdNEsC7dTstw0fJ9fJAERs3kJuzc3VZXrcsoCEADFJVaUQ1x6bL/f2jPv6mNpIkic77WC2Lu1mTdrNmtMOZuuSPFlMbaRn3NcfnS/3SimuTVLVADEgQY9blpury+Yt5NZZ23LRiOf6xnzv/CNufWMx9h2I2fz33Hv3+90APWO+aUF07x2LDwL0Hoj7+97ySt9bXuk9EPcD9I7FBxdE954x39R49rvnv+fedyBmfWMxNrH3Lhrx3AwOLNhXX01L8pRXzQHXNlEr+94j54QlC/bFnyRn6Q+8CvFw9lXV5JD0stfLTZA28HdZbMbnwwKekjxkr9t9h78U7jp9fxzRVllsZTdAJK9CndWHvyBPA3xYD3W9SQOYYThoEMRsY8ODtvghfm4RDflkiDpnMMEmLxABxAhSJx/aGLK32aQBw7UFIETdqIHfSXRHcA0Em7Sbgac/koGFe+NuzetSr1qUoMEyK7SonqlGcXSJ1D42JgXEP21v0YjnTOmomB3URDs9WpS8BqvanjcXh/M+koHEtJ8qEEFbINZ4bd8Sef/sPfH3X3zdV1kVIdr42BK96KwRfqEd/jUrWAagnZpYkUdfX+LfOXuEvxLo1zxeK9n2sSXhG2ftia9pykVeawwsNfpndIFG6wh1Rw0PjYCOAKhxoUbmJSndkjEHEU8y60+E7uDaG1x7E6E7yawfEZfM5iQp3RqZp8aFzcMdSRpYHuqORjo+PPiUERpDFAeCNccrEDLQZtNMNY86JLGRLWjY2ZRtoE17auiKNTGtWfNphToZgFMUkS6LLlqDxOz05v6wZnR5HcGYABfNGNcqR0NslqCqiZqOg4saEzrJUUlxcYYbAdrpWlNCRDQI7l6c0YZLX467NadLrWZRgwaLVsijZ5bGKY4O/Jck3OK59n46qthBDdpp0aLmNHjN9uy+5OMkjAwFZWkWgWgx36mdsRBXjw4kmy94wX+qeVKPaJbjh2mZM6TTv2XFRhG0g+AFflVv8zeSGj+WgFmV+t+vkO9f8KKvzndqZ1awGIBEIUaGZimB/kGqfDtEFHCtOG6yHtgsZpXWHv2eVaH2dra1TnKoLc+dNsWJPJQj9+eKXJqbz52ag/K43dcgsa3XihAiAohUG75mdEHpCDukbKNpThuEKXnMt+viS3b63cNXhruqB7k/VRDXm3ctl9HsHTsgZapSppq9Ywd2LZdRcW5OFapv2P3DV4a7Lv5T9qN8uy72ksdgkOYUKdto6Qg7ZtUDl+3I1ua6wkO1DywTlQTxqHkNVolrX1yZ/PqKnb7eo323HnVRCPHrLd3hAYDqMdZldR5Ng41K0J+9sEI2Xr4j+6a2hIetahGX4OZZbq4mtRPx9pdWJg/PCGDQXUdB3nnWhpJ2XZaVLAoEFNOcqtfihudWJfd8+TmfV6+hL18t/7zy2bgF4PmrwsAl27wnzWF/Xi7vLd+eDUoubLCaGYY6xKRdQ1ayv/Ud00sXrcHvmU0PPCIS1fQ2qVgpVVWNWMhEpWyeaw0bvrLdd+UzVrWEBvmevyoMPH9VGACY42RJxqqvbPddudawQSYb32rEUlWVipXU9LZHBk6qoRklWLPFwyMDElc86delrTxGRGNmUaQhyUKLBs1BfaIhyQR9191E0NNcOCftoMtqECsNSebuMSQaCFh9Mrtx57Xp1ikf/1aUrtjhyc6Vkq16vH592pps1oSOrNQUpY0h5hoagUwXpVYDixZlCtOxpF0TyyjaJLc8c4M8MYX9qbJ86sWr/+jnpm08kLZweaxCrJj7NFnenNz4NBxxNLSohBzUK/ZSfVLXbbtJXp3N+SfejE6myvW6J+PtEO4UOF9TsKxxajdvygVBAmgCVgcXduFs2notD4HYx9P+ma9mg+46xdYVg57MvZhrPHK9m12Ga79DZwPECijjogyJ6uNvHR7eNryucTWbjvH/Ndv6F7slMVnXNeh+AAAAAElFTkSuQmCC",
    'servicos': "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",
    'restauracao': "iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAAFG0lEQVR42uWWXYhdVxXHf2vv83XPnXsnmQ9skxhKTVIsPrTUCnlpyIOCYgkRMgWV2FCJVig+iNin3jvoi/VBCr6kakGsohMqCBKkkdJgEB+kobWp/ZpA07SdyTS5nft57jln7+XDzMRMM0noePuiCzZszmav/T9r/dd/Lfh/Nxm5R1VBRB+a+/lEtVb7kYev5GUxkYThoiK/bcf9xq/2H8k+FgCqKs1mU967Z89EZM2zYZrcbYcF905v52+L5wmqKYN252S75Q8+ffhwD8CMEsDM8eNmdnbWh+iP0y21u/vtdh4i+pmJW8CrDpbbRTpe/3x9qzTX7gSjDP1xEXf05Nw4g+HBwXLHCxI6VemVOQiiEAy7PQ88CHx/pBFoNJsCELhsGqGu3huvShpG1MMYVRBBvHNGkKm1eyMDMNtsKkA4cO+DdFTEV4KQA7d9mheW3mHoSgRRsdYrXBo5AET00NycfeLgkQ9U+GOlPmac9/nv3nzJP/fOvFpjvKoWcTU1KL8ePQDgzrNntdFomMCZHwzbvVeTrfW44wuTRrEEQWDGJrdGWbtzOvPZY9cjoTQajU2X5iywD8ypA19dPDL3y/vESiMQ8yVV3QK83293/7Dc8j98+vA3ex+fEH3IHjlxIh4box65Smt2//7yarG6BsC+7/xszAyGnyoGbVVvBfJ1zqIoIgxX9kUBeb7+XIzVsJKIDSutk8e++3bz+eftlUeBOZ2zMxzya49fkwLb6z5QqU//wsWpioggKwhFBAXK0jPIHSIQVy3puMGrwqo7RbFBxKB7+e8ishfUoYiiiAgzMuM+HKF1AIqyCMbTOlFcc6pl4BWcV4rSY0XYtiXhrl1b6GeO1y+0efdyRi0JrioE48DbQbdlr+o2KjfIdLC+kkRRRdXhvSMKLbVKxJ7tNS4uD7nUHrJzukJgDV/87C2cmW/xzF/PE4VrxaSAIldicnPbUIqNCLmD2z6R8vD9u9k+VeGnz7zGS+c+4Nif5vGqTNYjvv3l3XzjC7fz1J/PkSZ2U5zeUAc8EAbCuYUurW7O0vKQ1y+0qcSWWhowXg3pZiWPz73C7beOcdeurQyGK9wYCQADZLlnz44aw8Lx+O9fISscRgTnFeeVJLIUpXL65SU+d8ckhfOIjCgCmBXyTdVjWp2cf73dxq80k/80Pw/GCAuXM8YqAYExqOqIAABGoDsoqSYBSWSvya6qkkSGqfGYvPA4VWRUHFAPcWh57UKHqfGYndMpnUFBYAVjBGuF3tBxYO8ODt23k9Nnl7Cb1NSNASgEVmj3C06+sMDD9+9msh5zuZPT7hX0M0caW+7ZPcGtkxU+OZ1ijUH56Cm4zkSkeO+pJpbnziyQhIZHH7iTF+dbXOrknL/YY7GVMf9eh7+cWeD8xR5hIKsc0M0DUF1RYGMDVFZkbCy1nPjHIi+/1eHeOybZtWOc3MEb7/Z56tm3KEtPYA1xGCBiAI98BDIE64TQREXW75H1e6tqIFeE6Y35Jf756jlUIQrMCjEFBKFAyVdbgjUBpafcDADdNmG2hWGPrN+9RtRSCyaQKxzxXjfijgQmpFrT6aNHj4VPPkm5+hd6UwBfe+SJehIV3wrDgsRYez1Zu5E3AaPqXRSnuwZZZwbkN/sajeDU7Gx50yqI4+GjYZTsGA4L7xXxXtlouet8XztzHinKElQf+/r3flI91Wy6GzUJcxUDHnRlocbIfzUliWDKIvdRnOwJRfeuDqsjnT3/t+zfxC9kldwmSd4AAAAASUVORK5CYII=",
    'drivers': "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",
    'sistema': "iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAAFdElEQVR42u1WS2yUVRT+zn388+rDDiK2VkVEIulCDA12QRRN1GjUhcJsjGFhoomPNbqiJCa6N74WLgCNyV9RMUREoyWu0BSjkVoFqQqkPiiDTNuZzn/vPcfFTNtpZxogcScnucn/5+Sc851zvnPuBa7I/12o8efW0lsvqnTqeUncNWBW/2kkpZgi+zfPVl/9qePpl5sArCu+/YLpyr2MIOBZd0nQSdUwCjMgl4AhbQFN8OdnXjyef/IVADBzSmG7gxMjfGHmNSLshgW8KEYjFgtYUuQSFiWekXIlAEBVdTAZZSNFTliW2hhiBQf4crJddeaeFbY7ACwB4ExnmBESn3njl57CjxdNR0St+XPoAQAYv3bbQRDxxUzWTsRlmZHnxJnO+arMfbA3YGcQoHOIY42REQsRVTuxhggBwA0/7bkJAHrPDXXrbPaAzmYPXHfmnR4AuOG3mg6yUyGO9bz9yIhFHOsAnWNnwN6gGUAw4GAQnGIUCgHj4wyi2sGo3IXDevVvH+00q7pHbvz1wy1mJtrop3nWTYWqDu233fT7/nvNVd1HV//+4Q6gj7BtVObtx8cZhUIITvFcnCYA4g3EG8DZpaUmYBCnx8/mJOiCSJRH0F8Iov0StaeR6kgR7AFOcEgk1SXBFFaOIgMMArJ4yuDsQpy6mIUKWFCwjZjqbCcBIOPAhd5TcX8opk4q29YtiWNUKwch0FDmfooy5Ccrp06vrWwCFUJrFlhw0JAGrWnkACmD4NXi7Imk99in+RClN8qUXyWELujIc+Ifn+h7MAaA3rEvHxcT7RHHK3rG8tvw8/DkLGW+Ka4bKEGEMDRUK4Cz0KIgXpbnwKIWDA0pAEhCdLvuuuYzZDr2UtSe9heqxyb67osxMmIxPGzOrL/nXX8hOQ7blqNs53uq4+rPbVK9tWnZOYulHDCNHIAyAJqXEHF6yk+WT6KSZCmb6QanrkIca/T3OwBY+8knqSmkOoLTkKnqHzChDDblltPrzaIKLGoByIAbp7lQ6+VfJ84cxZo167vhOv20GVPZztUrb069bn/45qUwHXQp0oOUzvZwaeoPp9LrzycoY+Mdoc4hRhzruRYoZYDWLbDgYJunAABGRwX9/c5V2wcEWc1VBcrln6pOq58D7BhyK7ZzhcA6Z8mpTejvdxgcbPbj7EKclovI22XGEMgfOdLBbN6ifE9XmHHf+rOlY6BMRiiT9pNT34cZ9z3le69GUG+uOvRdrm7cNIbsbetFJN5AgkHil8wukQCDKA4MlCD2UX9ual9xoryZVedDNdAGEnIPa2c2+8nSB8Fj61/3b5ipGy+6ohIPkrDsHjCAM6CQYQyLQeWExnBDBltEFe+krwFshYjigycMRSjW8pTo/Fd9ZeyixwAAw1Lzu2WwlmDdF4VfmJ0GArckoUCnAElSuJs8AL/8VUxcAk4CWNFSX7NvFA8A/PmvKUgk8CxNAEKIxpRp75Ny8fXcgdOfAYyWN1x9OS1zQ7bWiShAgZNwH6Xbicvhx+YKODwjpdn9Kn/jBmhsaH4vLREGUJmtfWfSTRt8MYC5LIFQPPuPODzT8kkWvX/6Fsp0bKcQrkVwBCGqJcAK9dcPBASCgNFGJI/UE/8YCtPzOgBgBpHiOhcF2opo/adUSruTrdefaEa5Uy7vDRifykRD53w0dM4jPpW5LNuGWNSk2AIFHJ6jPoDDiM5uXMcm3YakLGCrIE4UVA8r2QcAiukxBk+ALEE5RpQl5Wenk5VHj8/5mPd3GIxdC9yiiyLdRaz2lo9QW+YOlKuA0gt9DXWya7PgiQOQTUGmK1/zE9mBOR/LhTCXUjHx1sksBIkKgOiFcTS1sF4amK8CFDS8dbgiV+QS5F+iidR/A3T+RAAAAABJRU5ErkJggg==",
    'limpeza': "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",
    'painel': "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",
    'inicializacao': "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",
}


def icon_scale(w, size):
    """(zoom, subsample) para um ícone de `w` px caber em `size` px. Arredonda para baixo do quadro: se passar, o Canvas corta as bordas."""
    if w <= size: return 1, 1
    return max(((z, -(-w * z // size)) for z in range(1, 9)), key=lambda p: -(-w * p[0] // p[1]))

def fit_icon(img, size):
    z, s = icon_scale(max(img.width(), img.height()), size)
    return img if s == 1 else img.zoom(z).subsample(s)

def pick_font():
    families = set(tkfont.families())
    for name in ("Segoe UI Variable Text", "Segoe UI", "Inter", "DejaVu Sans", "Helvetica"):
        if name in families: return name
    return "TkDefaultFont"

def _bg_of(widget):
    try: return widget.cget("bg")
    except Exception: return C["bg"]

def keyboard_focusable(widget, activate, bg=None):
    """Tab chega no controle, aparece um anel de foco e Enter ou Espaço acionam. Sem mouse o app continua usável."""
    try:
        ring_bg = bg if bg is not None else _bg_of(widget.master)
        widget.configure(takefocus=1, highlightthickness=2, highlightcolor=C["text"], highlightbackground=ring_bg)
    except tk.TclError: return
    for key in ("<Return>", "<KP_Enter>", "<space>"):
        widget.bind(key, lambda *_: (activate(), "break")[1], add="+")

def _round_pts(x1, y1, x2, y2, r):
    r = max(2, min(r, (x2 - x1) / 2, (y2 - y1) / 2))
    return [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]

def round_rect(cv, x1, y1, x2, y2, r, fill="", outline="", width=1, tags=()):
    """Retângulo arredondado com cantos iguais. A borda é feita de arcos e retas: no Tk, o contorno de um
    polígono suavizado sai serrilhado e torto nos cantos (era o defeito da caixa Buscar com o mouse em cima)."""
    r = max(1, min(r, (x2 - x1) / 2, (y2 - y1) / 2))
    if fill: cv.create_polygon(_round_pts(x1, y1, x2, y2, r), smooth=True, fill=fill, outline="", tags=tags)
    if outline:
        d = 2 * r; o = dict(style="arc", outline=outline, width=width, tags=tags)
        cv.create_arc(x1, y1, x1 + d, y1 + d, start=90, extent=90, **o)
        cv.create_arc(x2 - d, y1, x2, y1 + d, start=0, extent=90, **o)
        cv.create_arc(x2 - d, y2 - d, x2, y2, start=270, extent=90, **o)
        cv.create_arc(x1, y2 - d, x1 + d, y2, start=180, extent=90, **o)
        L = dict(fill=outline, width=width, tags=tags)
        cv.create_line(x1 + r, y1, x2 - r, y1, **L); cv.create_line(x1 + r, y2, x2 - r, y2, **L)
        cv.create_line(x1, y1 + r, x1, y2 - r, **L); cv.create_line(x2, y1 + r, x2, y2 - r, **L)

def pill_tag(parent, text, fg, bg, fill=None, font=("Segoe UI", 8, "bold"), mark=None):
    """Etiqueta em formato de pílula (cantos totalmente arredondados).
    mark="check" põe um visto (estado bom); mark="dot" um ponto aceso (erro, alerta, rodando); com mark ganha borda."""
    f = tkfont.Font(family=font[0], size=font[1], weight=font[2] if len(font) > 2 else "normal")
    extra = 14 if mark else 0
    w, h = f.measure(text) + 20 + extra, f.metrics("linespace") + 8
    cv = tk.Canvas(parent, width=w, height=h, bg=bg, highlightthickness=0, bd=0)
    body = fill or _lerp_color(bg, fg, 0.14)
    cv.create_polygon(_round_pts(1, 1, w - 1, h - 1, h / 2 - 1), smooth=True, fill=body,
                      outline=_lerp_color(body, fg, 0.5) if mark else "")
    if mark == "check":
        cv.create_line(10, h / 2, 13, h / 2 + 3, 18, h / 2 - 3.5, fill=fg, width=2, capstyle="round", joinstyle="round")
    elif mark == "dot":
        cv.create_oval(8, h / 2 - 6, 20, h / 2 + 6, fill=_lerp_color(body, fg, 0.3), outline="")
        cv.create_oval(11, h / 2 - 3, 17, h / 2 + 3, fill=fg, outline="")
    cv.create_text(w / 2 + extra / 2, h / 2, text=text, fill=fg, font=f)
    cv._font = f  # mantém a fonte viva enquanto o canvas existir
    return cv

def _hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

def _rgb_hex(rgb):
    return "#%02X%02X%02X" % tuple(max(0, min(255, round(c))) for c in rgb)

def _lerp_color(c1, c2, t):
    if c1 == c2: return c1
    a, b = _hex_rgb(c1), _hex_rgb(c2)
    return _rgb_hex(tuple(a[i] + (b[i] - a[i]) * t for i in range(3)))

def score_level(score):
    """(palavra, cor) da nota. 90 é a mesma marca do "Seu PC está no máximo"."""
    return ("Ótimo", C["ok"]) if score >= 90 else ("Bom", C["ok"]) if score >= 70 else ("Regular", C["warn"]) if score >= 50 else ("Precisa de atenção", C["risk"])

class Ring:
    """Anel de progresso com borda lisa. O arco do Canvas do Tk sai serrilhado, então a imagem é calculada ponto a ponto."""
    def __init__(self, size, r, w, bg, track):
        rgb = lambda c: _hex_rgb(theme_color(c, THEME, HC_COLORS))   # imagem não passa pela tradução do alto contraste
        self.rgb, self.size, self.r, self.w, half = rgb, size, r, w, w / 2 + 0.5
        b, t = rgb(bg), rgb(track); self.base = bytearray(bytes(int(x) for x in b) * (size * size)); self.points = []
        for y in range(size):
            for x in range(size):
                dx, dy = x + 0.5 - size / 2, y + 0.5 - size / 2; cover = min(1.0, half - abs(math.hypot(dx, dy) - r))
                if cover <= 0: continue
                at = (y * size + x) * 3
                for k in range(3): self.base[at + k] = int(b[k] + (t[k] - b[k]) * cover)
                self.points.append((at, dx, dy, cover, math.atan2(dx, -dy) / (2 * math.pi) * 100 % 100))   # posição de 0 a 100, a partir do topo
    def draw(self, value, color):
        """PPM do anel preenchido até `value` (0 a 100), com as duas pontas redondas."""
        out = bytearray(self.base); c = self.rgb(color); half = self.w / 2 + 0.5; tip = self.w / self.r * 10
        end = 2 * math.pi * value / 100; ex, ey = self.r * math.sin(end), -self.r * math.cos(end)
        for at, dx, dy, cover, pos in self.points if value > 0 else ():
            if pos > value:
                if value + tip < pos < 100 - tip: continue
                cover = min(cover, max(half - math.hypot(dx - ex, dy - ey), half - math.hypot(dx, dy + self.r)))
                if cover <= 0: continue
            for k in range(3): out[at + k] = int(out[at + k] + (c[k] - out[at + k]) * cover)
        return b"P6 %d %d 255\n" % (self.size, self.size) + bytes(out)

class Card(tk.Frame):
    def __init__(self, parent, bg=C["surface"], border=C["border"], hover_border=None, radius=14, pad=18, outer_bg=None):
        outer_bg = outer_bg if outer_bg is not None else _bg_of(parent)
        super().__init__(parent, bg=outer_bg)
        self.canvas = tk.Canvas(self, bg=outer_bg, highlightthickness=0, bd=0)
        self.canvas.place(x=0, y=0, relwidth=1, relheight=1)
        self.content = tk.Frame(self, bg=bg)
        self.content.pack(fill="both", expand=True, padx=pad, pady=pad)
        hover_border = C["ember"] if hover_border else None   # uma cor só ao passar o mouse, em qualquer cartão
        self.bg_color, self.border, self.hover_border = bg, border, hover_border
        self.hover_bg = _lerp_color(bg, "#FFFFFF", 0.03) if hover_border else None
        self.radius = radius
        self._leave_job = None; self._t = 0.0; self._target = 0.0; self._running = False; self._anim_job = None
        self.bind("<Configure>", self._redraw)
        self.bind("<Destroy>", self._on_destroy, add="+")
        if hover_border: self.after(1, self._arm)
    def _arm(self): self._bind_tree(self); self._redraw()
    def _bind_tree(self, widget):
        widget.bind("<Enter>", self._enter, add="+"); widget.bind("<Leave>", self._leave, add="+")
        for child in widget.winfo_children(): self._bind_tree(child)
    def _on_destroy(self, _=None):
        for job in (self._leave_job, self._anim_job):
            if job:
                try: self.after_cancel(job)
                except Exception: pass
    def _enter(self, _=None):
        if self._leave_job: self.after_cancel(self._leave_job)
        self._leave_job = None; self._target = 1.0; self._kick()
    def _leave(self, _=None):
        def check():
            self._leave_job = None
            try:
                x, y = self.winfo_pointerx(), self.winfo_pointery()
                x0, y0 = self.winfo_rootx(), self.winfo_rooty()
                inside = (x0 <= x <= x0 + self.winfo_width() and y0 <= y <= y0 + self.winfo_height())
            except tk.TclError: inside = False
            if not inside: self._target = 0.0; self._kick()
        self._leave_job = self.after(70, check)
    def _kick(self):
        if not self._running: self._running = True; self._step()
    def _step(self):
        diff = self._target - self._t
        if abs(diff) < 0.03:
            self._t = self._target; self._running = False; self._anim_job = None; self._redraw(); return
        self._t += diff * 0.35; self._redraw()
        try: self._anim_job = self.after(15, self._step)
        except tk.TclError: self._running = False
    def _redraw(self, event=None):
        try: w, h = self.winfo_width(), self.winfo_height()
        except tk.TclError: return
        if w < 4 or h < 4: return
        self.canvas.delete("shape")
        t = self._t if self.hover_border else 0.0
        outline = _lerp_color(self.border, self.hover_border or self.border, t)
        fill = _lerp_color(self.bg_color, self.hover_bg or self.bg_color, t)
        self.canvas.create_polygon(_round_pts(1, 1, w - 1, h - 1, self.radius), smooth=True, fill=fill, outline=outline, width=1.2 + 0.8 * t, tags="shape")
        self.canvas.tag_lower("shape")

class PillButton(tk.Canvas):
    def __init__(self, parent, text, command, fill, fg, hover, bg, font=("Segoe UI", 10, "bold"), padx=20, height=36, outline=None, width=None, icon_data=None, icon_size=18):
        self.font_obj = tkfont.Font(family=font[0], size=font[1], weight=font[2] if len(font) > 2 else "normal")
        self.icon_data = icon_data
        self.icon_size = int(icon_size)
        icon_extra = (self.icon_size + 8) if icon_data else 0
        w = width or (self.font_obj.measure(text) + padx * 2 + icon_extra)
        super().__init__(parent, width=w, height=height, bg=bg, highlightthickness=0, bd=0)
        self.fill, self.hover, self.command = fill, hover, command
        self.fg = fg
        self.base_outline = outline or fill
        self.enabled = True
        self.shape = self._round(2, 2, w - 2, height - 2, 9, fill=fill, outline=self.base_outline, width=1)
        if icon_data:
            try:
                raw = tk.PhotoImage(data=icon_data)
                # Reduz o ícone com boa nitidez usando subsample quando possível.
                factor = max(1, raw.width() // self.icon_size)
                self._icon = raw.subsample(factor, factor) if factor > 1 else raw
                content_w = self._icon.width() + 8 + self.font_obj.measure(text)
                start = (w - content_w) / 2
                self.icon_item = self.create_image(start + self._icon.width()/2, height/2, image=self._icon)
                self.label = self.create_text(start + self._icon.width() + 8 + self.font_obj.measure(text)/2, height/2, text=text, fill=fg, font=self.font_obj)
            except tk.TclError:
                self._icon = None
                self.label = self.create_text(w / 2, height / 2, text=text, fill=fg, font=self.font_obj)
        else:
            self._icon = None
            self.label = self.create_text(w / 2, height / 2, text=text, fill=fg, font=self.font_obj)
        for seq, fn in (("<Enter>", self._on_enter), ("<Leave>", self._on_leave), ("<Button-1>", self._on_click)):
            self.bind(seq, fn)
        keyboard_focusable(self, lambda: self._on_click(None), bg)
        self._t = 0.0; self._target = 0.0; self._running = False; self._anim_job = None
        self.bind("<Destroy>", self._on_destroy, add="+")
    def _on_destroy(self, _=None):
        self._running = False
        if self._anim_job:
            try: self.after_cancel(self._anim_job)
            except Exception: pass
            self._anim_job = None
    def _round(self, x1, y1, x2, y2, r, **kw):
        pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
        return self.create_polygon(pts, smooth=True, **kw)
    def _on_enter(self, _):
        if self.enabled: self._target = 1.0; self._kick(); self.configure(cursor="hand2")
    def _on_leave(self, _):
        if self.enabled: self._target = 0.0; self._kick()
    def _on_click(self, _):
        if self.enabled and self.command: self.command()
    def set_enabled(self, value):
        self.enabled = value
        if not value:
            self._target = 0.0
            self._t = 0.0
        self._redraw()
    def set_colors(self, fill, fg, hover, outline=None):
        """Troca a cor do botão já desenhado (ex.: fica verde quando há algo selecionado)."""
        self.fill, self.fg, self.hover, self.base_outline = fill, fg, hover, outline or fill
        self._redraw()
    def _kick(self):
        if not self._running: self._running = True; self._step()
    def _step(self):
        diff = self._target - self._t
        if abs(diff) < 0.05:
            self._t = self._target; self._running = False; self._anim_job = None; self._redraw(); return
        self._t += diff * 0.3; self._redraw()
        try: self._anim_job = self.after(15, self._step)
        except tk.TclError: self._running = False
    def _redraw(self):
        if self.enabled:
            # A borda acompanha o hover e cria um brilho discreto sem parecer "botão de site".
            fill = _lerp_color(self.fill, self.hover, self._t)
            outline = _lerp_color(self.base_outline, self.hover, min(1.0, self._t * 1.15))
            self.itemconfig(
                self.shape,
                fill=fill,
                outline=outline,
                width=1 + (1.6 * self._t),
            )
            self.itemconfig(self.label, fill=self.fg)
        else:
            self.itemconfig(self.shape, fill=C["raised"], outline=C["border"], width=1)
            self.itemconfig(self.label, fill=C["faint"])

class PulseButton(PillButton):
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self._p = 0.0
        self._pulse_job = None
        self._pulse()
    def _pulse(self):
        if not self.winfo_exists(): return
        try:
            self._p += 0.09
            if self.enabled:
                glow = 0.35 + 0.35 * math.sin(self._p)
                self.itemconfig(self.shape, outline=_lerp_color(self.fill, self.hover, glow), width=2)
            self._pulse_job = self.after(50, self._pulse)
        except tk.TclError:
            self._pulse_job = None
    def _on_destroy(self, _=None):
        super()._on_destroy(_)
        if self._pulse_job:
            try: self.after_cancel(self._pulse_job)
            except Exception: pass
            self._pulse_job = None

LUPA_ICON_DATA = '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'

LOADING_FRAMES = ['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']

class Spinner(tk.Canvas):
    """Spinner baseado no ícone loading.png fornecido pelo usuário.
    O desenho é preservado e apenas gira suavemente em ciclos.
    """
    def __init__(self, parent, bg, size=20, color=C["blue"]):
        # O parâmetro color é mantido por compatibilidade com as chamadas existentes.
        super().__init__(parent, width=size, height=size, bg=bg, highlightthickness=0, bd=0)
        self.size = int(size)
        self._frame = 0
        self._run = True
        self._job = None
        self._images = []
        self._build_images()
        self.image_item = self.create_image(self.size / 2, self.size / 2, image=self._images[0])
        self.bind("<Destroy>", lambda e: self.stop(), add="+")
        self._spin()

    def _build_images(self):
        # 64 px dá margem para reduzir com boa nitidez; PhotoImage faz o downsample
        # sem depender de arquivos externos ou de bibliotecas adicionais em runtime.
        for data in LOADING_FRAMES:
            try:
                base = tk.PhotoImage(data=data)
                if self.size <= 16:
                    img = base.subsample(4, 4)
                elif self.size <= 32:
                    img = base.subsample(2, 2)
                else:
                    img = base
                self._images.append(img)
            except tk.TclError:
                self._images = []
                break
        if not self._images:
            # Fallback mínimo caso o Tk não consiga decodificar uma imagem.
            self._images = [tk.PhotoImage(width=max(8, self.size), height=max(8, self.size))]

    def start(self):
        if self._run:
            return
        self._run = True
        try:
            self._spin()
        except tk.TclError:
            self._run = False

    def _spin(self):
        if not self._run or not self.winfo_exists():
            return
        try:
            self._frame = (self._frame + 1) % len(self._images)
            self.itemconfig(self.image_item, image=self._images[self._frame])
            self._job = self.after(45, self._spin)
        except tk.TclError:
            self._run = False
            self._job = None

    def stop(self):
        self._run = False
        if self._job:
            try:
                self.after_cancel(self._job)
            except Exception:
                pass
            self._job = None

class Tooltip:
    """Balão de ajuda simples: passa o mouse sobre o widget para ver uma explicação
    em linguagem simples. Usado para não sobrecarregar a tela com texto o tempo
    todo, mas deixar a explicação a um passe de mouse de distância."""
    def __init__(self, widget, text, wraplength=260):
        self.widget = widget; self.text = text; self.wraplength = wraplength
        self.tip = None; self._job = None
        widget.bind("<Enter>", self._schedule, add="+")
        widget.bind("<Leave>", self._hide, add="+")
        widget.bind("<Destroy>", self._hide, add="+")

    def _schedule(self, _=None):
        self._cancel()
        try: self._job = self.widget.after(400, self._show)
        except tk.TclError: pass

    def _cancel(self):
        if self._job:
            try: self.widget.after_cancel(self._job)
            except Exception: pass
            self._job = None

    def _show(self):
        if self.tip or not self.widget.winfo_exists(): return
        x = self.widget.winfo_rootx() + 12
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 8
        self.tip = tk.Toplevel(self.widget)
        self.tip.wm_overrideredirect(True)
        try: self.tip.wm_attributes("-topmost", True)
        except tk.TclError: pass
        frame = tk.Frame(self.tip, bg=C["ember"], bd=0)
        frame.pack()
        inner = tk.Frame(frame, bg=C["raised"], bd=0)
        inner.pack(padx=1, pady=1)
        tk.Label(inner, text=self.text, bg=C["raised"], fg=C["text"], font=("TkDefaultFont", 9),
                 wraplength=self.wraplength, justify="left", padx=10, pady=7).pack()
        self.tip.wm_geometry(f"+{x}+{y}")

    def _hide(self, _=None):
        self._cancel()
        if self.tip:
            try: self.tip.destroy()
            except Exception: pass
            self.tip = None


class StatusBadge(tk.Canvas):
    """Badge arredondado para estados como Aplicado, Desativado e Manual."""
    def __init__(self,parent,text="",bg=None,fg=None,fill=None,height=24,font=None,outline=None):
        self.parent_bg = bg if bg is not None else _bg_of(parent)
        self.fill = fill or C["raised"]; self.fg = fg or C["text"]; self.outline = outline or self.fill; self.font = font or ("Segoe UI",9,"bold")
        self.height=height
        self.font_obj=tkfont.Font(family=self.font[0],size=self.font[1],weight=self.font[2] if len(self.font)>2 else "normal")
        self.text=text
        width=max(42,self.font_obj.measure(text)+18)
        super().__init__(parent,width=width,height=height,bg=self.parent_bg,highlightthickness=0,bd=0)
        self._draw()
    def _draw(self):
        self.delete("all")
        w=max(42,self.font_obj.measure(self.text)+18)
        self.configure(width=w,height=self.height)
        self.create_polygon(_round_pts(1,1,w-1,self.height-1,self.height//2),smooth=True,fill=self.fill,outline=self.outline,width=1.2)
        self.create_text(w/2,self.height/2,text=self.text,fill=self.fg,font=self.font_obj)
    def set(self,text,fill=None,fg=None,outline=None):
        self.text=text
        if fill is not None:self.fill=fill
        if fg is not None:self.fg=fg
        if outline is not None:self.outline=outline
        self._draw()


class CheckBadge(tk.Canvas):
    """Checkbox grande e legível para escolhas importantes antes de aplicar."""
    W, H = 34, 34

    def __init__(self, parent, variable, bg=None, size=34):
        self.variable = variable
        self.W = self.H = size
        self.bg_color = bg if bg is not None else _bg_of(parent)
        super().__init__(parent, width=self.W, height=self.H, bg=self.bg_color,
                         highlightthickness=0, bd=0, cursor="hand2")
        self._hover = False
        self.bind("<Enter>", self._enter)
        self.bind("<Leave>", self._leave)
        self.bind("<Button-1>", self._click); keyboard_focusable(self, self._click, self.bg_color)
        variable.trace_add("write", lambda *_: self._paint())
        self._paint()

    def _enter(self, _=None):
        self._hover = True
        self._paint()

    def _leave(self, _=None):
        self._hover = False
        self._paint()

    def _click(self, _=None):
        self.variable.set(not bool(self.variable.get()))

    def _paint(self):
        try:
            checked = bool(self.variable.get())
            self.delete("all")
            if checked:
                fill = C["ok_hi"] if self._hover else C["ok"]
                k = self.W / 34
                self.create_polygon(_round_pts(2, 2, self.W - 2, self.H - 2, 12 * k),
                                    smooth=True, fill=fill, outline="#B8FFE0", width=1.5)
                self.create_line(9 * k, 17 * k, 15 * k, 23 * k, 26 * k, 10 * k, fill="#FFFFFF", width=max(2, 3 * k),
                                 capstyle="round", joinstyle="round")
            else:
                fill = C["raised"] if not self._hover else _lerp_color(C["raised"], C["border"], 0.7)
                self.create_polygon(_round_pts(2, 2, self.W - 2, self.H - 2, 12 * self.W / 34),
                                    smooth=True, fill=fill,
                                    outline=(C["blue"] if self._hover else C["faint"]), width=1.5)
        except tk.TclError:
            pass


def labeled_check(parent, text, variable, bg, fg, font):
    """CheckBadge verde com texto ao lado; clicar no texto também marca/desmarca."""
    f = tk.Frame(parent, bg=bg)
    CheckBadge(f, variable, bg=bg, size=22).pack(side="left", padx=(0, 8))
    lbl = tk.Label(f, text=text, bg=bg, fg=fg, font=font, cursor="hand2"); lbl.pack(side="left")
    lbl.bind("<Button-1>", lambda _=None: variable.set(not bool(variable.get())))
    return f


class ToastManager:
    """Notificações internas elegantes, sem janelas transparentes problemáticas."""
    KIND_META = {
        "ok": (C["ok"], "Concluído"),
        "warn": (C["warn"], "Atenção"),
        "err": (C["risk"], "Erro"),
        "info": (C["blue"], "Informação"),
    }

    def __init__(self, root):
        self.root = root
        self.active = []
        # O host não pode ficar visível vazio: isso criava uma caixa escura
        # fixa no canto inferior direito depois que o toast era fechado.
        self.host = tk.Frame(root, bg=C["bg"], bd=0, highlightthickness=0)
        self._host_visible = False

    def _show_host(self):
        if self._host_visible:
            return
        try:
            self.host.place(relx=1.0, rely=1.0, x=-22, y=-50, anchor="se", width=430)
            self.host.lift()
            self._host_visible = True
        except tk.TclError:
            pass

    def _hide_host(self):
        if not self._host_visible:
            return
        try:
            self.host.place_forget()
            if not self.active:
                for child in self.host.winfo_children():
                    child.destroy()
        except tk.TclError:
            pass
        self._host_visible = False

    ICON = {"ok": "check", "warn": "aviso", "err": "erro", "info": "info"}

    def show(self, text, kind="ok", duration=3600, icon=None, action=None):
        self._show_host()
        color, title = self.KIND_META.get(kind, self.KIND_META["ok"])
        if len(self.active) >= 4:
            self._dismiss(self.active[0], immediate=True)

        outer = Card(self.host, bg=C["surface"], border=color, hover_border=None, radius=14, pad=1, outer_bg=C["bg"])
        outer.pack(fill="x", pady=(8, 0))
        card = outer.content

        accent = tk.Frame(card, bg=color, width=4)
        accent.pack(side="left", fill="y")
        body = tk.Frame(card, bg=C["surface"])
        body.pack(side="left", fill="both", expand=True, padx=(12, 8), pady=(10, 9))
        head = tk.Frame(body, bg=C["surface"])
        head.pack(fill="x")
        dot = tk.Canvas(head, width=12, height=12, bg=C["surface"], highlightthickness=0, bd=0)
        dot.create_oval(2, 2, 10, 10, fill=color, outline="")
        tile = tk.Canvas(card, width=34, height=34, bg=C["surface"], highlightthickness=0, bd=0)
        if put_tile3d(tile, icon or self.ICON.get(kind, "check"), 34):   # ícone 3D à esquerda no lugar do ponto
            tile.pack(side="left", anchor="n", padx=(10, 0), pady=(10, 0), before=body)
        else: dot.pack(side="left", padx=(0, 8))
        tk.Label(head, text=title, bg=C["surface"], fg=C["text"],
                 font=(self.root.option_get("*Font", "Segoe UI"), 9, "bold"), anchor="w").pack(side="left")
        close = tk.Label(head, text="×", bg=C["surface"], fg=C["faint"],
                         font=("Segoe UI", 13), cursor="hand2")
        close.pack(side="right")
        if action:   # ex.: ("Desfazer", função) — fecha o aviso e chama a função
            act = tk.Label(head, text=action[0], bg=C["surface"], fg=C["blue"], font=("Segoe UI", 9, "bold"), cursor="hand2")
            act.pack(side="right", padx=(0, 10))

        msg = tk.Label(body, text=text, bg=C["surface"], fg=C["dim"],
                       font=("Segoe UI", 9), wraplength=350, justify="left", anchor="w")
        msg.pack(fill="x", pady=(4, 7))
        bar = tk.Canvas(body, height=3, bg=C["border"], highlightthickness=0, bd=0)
        bar.pack(fill="x")
        fill = bar.create_rectangle(0, 0, 0, 3, fill=color, outline="")

        item = {"outer": outer, "bar": bar, "fill": fill, "born": time.perf_counter(),
                "duration": duration / 1000.0, "closed": False}
        self.active.append(item)

        close.bind("<Button-1>", lambda _e, item=item: self._dismiss(item))
        if action: act.bind("<Button-1>", lambda _e, item=item: (self._dismiss(item), action[1]()))
        for widget in (outer, card, accent, body, head, dot, tile, msg, bar):
            try: widget.bind("<Button-1>", lambda _e, item=item: self._dismiss(item), add="+")
            except Exception: pass

        self.host.lift()
        self._animate(item)

    def _animate(self, item):
        if item.get("closed"): return
        try:
            elapsed = time.perf_counter() - item["born"]
            t = max(0.0, min(1.0, elapsed / item["duration"]))
            w = item["bar"].winfo_width()
            item["bar"].coords(item["fill"], 0, 0, max(0, w * (1.0 - t)), 3)
            if t >= 1.0:
                self._dismiss(item)
                return
            self.root.after(20, lambda: self._animate(item))
        except tk.TclError:
            item["closed"] = True

    def _dismiss(self, item, immediate=False):
        if not item or item.get("closed"): return
        item["closed"] = True
        if item in self.active:
            self.active.remove(item)
        outer = item.get("outer")
        if not outer:
            if not self.active:
                self._hide_host()
            return
        if immediate:
            try: outer.destroy()
            except tk.TclError: pass
            if not self.active:
                self._hide_host()
            return
        # Pequena saída vertical antes de destruir para não parecer um corte seco.
        try:
            def finish():
                try: outer.destroy()
                except tk.TclError: pass
                if not self.active:
                    self._hide_host()
            steps = 8
            def step(i=0):
                if i >= steps:
                    finish(); return
                try:
                    outer.pack_configure(pady=(8 + int((steps-i) * 2), 0))
                    outer.after(18, lambda: step(i + 1))
                except tk.TclError:
                    finish()
            step()
        except tk.TclError:
            pass

        # O PNG preserva suas cores; não fazemos tint para evitar os ícones "bugados".


def smooth_points(P, n=4):
    """Curva suave (Catmull-Rom) pelos pontos: n pontos novos entre cada par. Mantém o primeiro e o último."""
    if len(P) < 3: return list(P)
    out = []
    for i in range(len(P) - 1):
        p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]
        for k in range(n):
            t = k / n; t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * (2 * p1[d] + (-p0[d] + p2[d]) * t + (2 * p0[d] - 5 * p1[d] + 4 * p2[d] - p3[d]) * t2 + (-p0[d] + 3 * p1[d] - 3 * p2[d] + p3[d]) * t3) for d in (0, 1)))
    out.append(P[-1]); return out

_TILE3D = {}

def asset_img(name, folder="icons3d"):
    """PhotoImage de assets/<folder>/<name>, guardada para não sumir; None se o arquivo não existe."""
    path = resource_path(os.path.join("assets", folder, name))
    if path not in _TILE3D:
        try: _TILE3D[path] = tk.PhotoImage(file=path) if os.path.isfile(path) else None
        except tk.TclError: _TILE3D[path] = None
    return _TILE3D[path]

def put_tile3d(cv, key, size):
    """Troca o ícone de traço do canvas pelo ícone 3D colorido (assets/icons3d), no tamanho mais próximo.
    Sem o arquivo, deixa o desenho de traço como está. Devolve True se trocou."""
    key = {"diagnostico": "analise", "programas": "atualizar"}.get(key, key)
    n = min((34, 36, 40, 46), key=lambda s: abs(s - size))
    path = resource_path(os.path.join("assets", "icons3d", f"{key}_{n}.png"))
    if not os.path.isfile(path): return False
    try:
        if path not in _TILE3D: _TILE3D[path] = tk.PhotoImage(file=path)
    except tk.TclError: return False
    cv.delete("all"); cv.create_image(int(cv.cget("width")) / 2, int(cv.cget("height")) / 2, image=_TILE3D[path])
    return True

# Ícone de cada otimização pelo que ela mexe (sem entrada: o ícone da tela dela).
TASK_ICON = {"unpark": "cpu", "turboboost": "cpu", "gpumax": "gpu", "hags": "gpu", "nv_telemetry": "olho", "amd_telemetry": "olho", "intel_telemetry": "olho",
             "nv_extras": "atualizar", "nv_overlay": "camera", "amd_panel": "inicializacao", "intel_panel": "inicializacao", "amd_events": "servicos", "amd_ulps": "lua", "mpo": "sistema", "power": "bateria", "fgpriority": "sistema",
             "visualfx": "olho", "sysmain": "ram", "hibernate": "lua", "gamemode": "camera", "mmcss": "audio", "cs2prio": "mira",
             "cs2cfg": "mira", "network": "ethernet", "privacy": "olho", "xbox": "xbox", "printer": "impressora",
             "rawinput": "mouse", "hidqueue": "teclado", "usbsuspend": "usb", "stickykeys": "teclado"}

def task_icon(task):
    return TASK_ICON.get(task.id, task.group)

def draw_line_icon(cv, key, x, y, c):
    """Ícones de traço num estilo só (substituem os PNGs coloridos misturados da 5.x)."""
    key = {"diagnostico": "analise", "programas": "atualizar"}.get(key, key)   # itens do menu que reusam um ícone
    L = dict(fill=c, width=2, capstyle="round", joinstyle="round")
    O = dict(outline=c, width=2)
    if key == "inicio":
        cv.create_line(x-10, y-1, x, y-10, x+10, y-1, **L); cv.create_line(x-7, y-3, x-7, y+9, x+7, y+9, x+7, y-3, **L)
    elif key == "painel":
        for dx in (-9, 2):
            for dy in (-9, 2): cv.create_rectangle(x+dx, y+dy, x+dx+7, y+dy+7, **O)
    elif key == "desempenho":
        cv.create_line(x+3, y-11, x-6, y+1, x+2, y+1, x-3, y+11, x+7, y-2, x-1, y-2, x+3, y-11, **L)
    elif key == "jogos":   # controle com as duas alças, direcional e dois botões
        cv.create_polygon(x-7, y-7, x+7, y-7, x+11, y-6, x+13, y-1, x+13, y+6, x+11, y+9, x+8, y+9, x+5, y+5,
                          x-5, y+5, x-8, y+9, x-11, y+9, x-13, y+6, x-13, y-1, x-11, y-6, smooth=True, fill="", **O)
        cv.create_line(x-9, y-1, x-4, y-1, **L); cv.create_line(x-6.5, y-3.5, x-6.5, y+1.5, **L)
        cv.create_oval(x+4, y-3, x+6.5, y-0.5, fill=c, outline=c); cv.create_oval(x+7.5, y, x+10, y+2.5, fill=c, outline=c)
    elif key == "xbox":   # controle de Xbox: analógico à esquerda, quatro botões em losango à direita
        cv.create_polygon(x-7, y-7, x+7, y-7, x+11, y-6, x+13, y-1, x+13, y+6, x+11, y+9, x+8, y+9, x+5, y+5,
                          x-5, y+5, x-8, y+9, x-11, y+9, x-13, y+6, x-13, y-1, x-11, y-6, smooth=True, fill="", **O)
        cv.create_oval(x-9, y-4.5, x-4, y+0.5, **O)
        for dx, dy in ((0, -2.8), (2.8, 0), (0, 2.8), (-2.8, 0)):
            cv.create_oval(x+6.5+dx-1.3, y-1.5+dy-1.3, x+6.5+dx+1.3, y-1.5+dy+1.3, fill=c, outline=c)
    elif key == "documento":   # folha com canto dobrado e linhas: relatório
        cv.create_line(x-7, y-11, x+3, y-11, x+8, y-6, x+8, y+11, x-7, y+11, x-7, y-11, **L); cv.create_line(x+3, y-11, x+3, y-6, x+8, y-6, **L)
        for dy in (-1, 3, 7): cv.create_line(x-3, y+dy, x+4, y+dy, **L)
    elif key == "copias":   # duas folhas, uma atrás da outra: arquivos repetidos
        cv.create_line(x-4, y-11, x+9, y-11, x+9, y+5, **L); cv.create_rectangle(x-9, y-6, x+4, y+11, **O)
    elif key == "logo":   # raio do PC Turbo
        cv.create_line(x+3, y-11, x-6, y+1, x+2, y+1, x-3, y+11, x+7, y-2, x-1, y-2, x+3, y-11, **L)
    elif key == "mais":   # sinal de mais: adicionar
        cv.create_line(x, y-9, x, y+9, **L); cv.create_line(x-9, y, x+9, y, **L)
    elif key == "aviso":   # triângulo com exclamação
        cv.create_polygon(x, y-10, x+11, y+9, x-11, y+9, fill="", **O); cv.create_line(x, y-3, x, y+3, **L)
        cv.create_oval(x-1.3, y+5, x+1.3, y+7.6, fill=c, outline=c)
    elif key == "erro":   # círculo com X
        cv.create_oval(x-10, y-10, x+10, y+10, **O); cv.create_line(x-4, y-4, x+4, y+4, **L); cv.create_line(x+4, y-4, x-4, y+4, **L)
    elif key == "info":   # círculo com i
        cv.create_oval(x-10, y-10, x+10, y+10, **O); cv.create_line(x, y-1, x, y+5, **L); cv.create_oval(x-1.4, y-6, x+1.4, y-3.2, fill=c, outline=c)
    elif key == "escudo":   # escudo com visto: antivírus
        cv.create_polygon(x, y-11, x+9, y-8, x+9, y, x+6, y+6, x, y+11, x-6, y+6, x-9, y, x-9, y-8, x, y-11, smooth=True, fill="", **O)
        cv.create_line(x-4, y, x-1, y+3, x+4, y-3, **L)
    elif key == "bateria":   # bateria deitada com carga
        cv.create_polygon(_round_pts(x-11, y-6, x+8, y+6, 2), smooth=True, fill="", **O)
        cv.create_rectangle(x+9, y-2.5, x+12, y+2.5, fill=c, outline=c); cv.create_rectangle(x-7.5, y-2.5, x+1, y+2.5, fill=c, outline=c)
    elif key == "olho":   # olho riscado: coleta e efeitos desligados
        cv.create_polygon(x-11, y, x-5, y-6, x, y-7, x+5, y-6, x+11, y, x+5, y+6, x, y+7, x-5, y+6, smooth=True, fill="", **O)
        cv.create_oval(x-3, y-3, x+3, y+3, fill=c, outline=c); cv.create_line(x-10, y+9, x+10, y-9, **L)
    elif key == "lua":   # hibernação
        pts = [(x + 10 * math.cos(math.radians(a)), y + 10 * math.sin(math.radians(a))) for a in range(60, 301, 15)]
        pts += [(x + 4 + 8 * math.cos(math.radians(a)), y - 2 + 8 * math.sin(math.radians(a))) for a in range(250, 79, -15)]
        cv.create_polygon(*[v for p in pts for v in p], fill="", **O)
    elif key == "mira":   # mira de jogo de tiro
        cv.create_oval(x-8, y-8, x+8, y+8, **O); cv.create_oval(x-1.5, y-1.5, x+1.5, y+1.5, fill=c, outline=c)
        for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)): cv.create_line(x+dx*4, y+dy*4, x+dx*11, y+dy*11, **L)
    elif key == "rede":
        cv.create_oval(x-10, y-10, x+10, y+10, **O); cv.create_oval(x-4, y-10, x+4, y+10, **O); cv.create_line(x-10, y, x+10, y, **L)
    elif key == "servicos":
        cv.create_oval(x-5, y-5, x+5, y+5, **O)
        for a in range(0, 360, 45):
            r = math.radians(a); cv.create_line(x+8*math.cos(r), y+8*math.sin(r), x+11*math.cos(r), y+11*math.sin(r), **L)
    elif key == "inicializacao":
        cv.create_arc(x-10, y-9, x+10, y+11, start=120, extent=300, style="arc", **O); cv.create_line(x, y-11, x, y, **L)
    elif key == "drivers":
        cv.create_rectangle(x-7, y-7, x+7, y+7, **O)
        for d in (-3, 3):
            cv.create_line(x+d, y-7, x+d, y-11, **L); cv.create_line(x+d, y+7, x+d, y+11, **L)
            cv.create_line(x-7, y+d, x-11, y+d, **L); cv.create_line(x+7, y+d, x+11, y+d, **L)
    elif key == "sistema":
        cv.create_rectangle(x-11, y-9, x+11, y+5, **O); cv.create_line(x, y+5, x, y+10, **L); cv.create_line(x-6, y+10, x+6, y+10, **L)
    elif key == "limpeza":
        cv.create_line(x-9, y-6, x+9, y-6, **L); cv.create_line(x-3, y-6, x-3, y-10, x+3, y-10, x+3, y-6, **L)
        cv.create_line(x-7, y-6, x-6, y+10, x+6, y+10, x+7, y-6, **L)
    elif key == "restauracao":   # relógio com seta voltando no tempo
        r, a0 = 10, math.radians(200)
        cv.create_arc(x-r, y-r, x+r, y+r, start=200, extent=300, style="arc", **O)
        px, py = x + r*math.cos(a0), y - r*math.sin(a0)
        cv.create_line(px-4.5, py-2, px, py, px+1.5, py-5, **L)
        cv.create_line(x, y-5, x, y, x+4, y+3, **L)
    elif key == "sobre":   # "i" de informação
        cv.create_oval(x-10, y-10, x+10, y+10, **O); cv.create_line(x, y-1, x, y+5, **L); cv.create_oval(x-1.5, y-6.5, x+1.5, y-3.5, fill=c, outline=c)
    elif key == "disco":   # HD visto de cima: carcaça, prato, eixo e braço de leitura
        cv.create_polygon(_round_pts(x-9, y-11, x+9, y+11, 3), smooth=True, fill="", **O)
        cv.create_oval(x-6.5, y-9, x+6.5, y+4, **O); cv.create_oval(x-1.5, y-4, x+1.5, y-1, fill=c, outline=c)
        cv.create_line(x-6, y+8.5, x+2, y+6.5, **L); cv.create_oval(x-7, y+7, x-4, y+10, fill=c, outline=c)
    elif key == "ferramentas":
        cv.create_line(x-9, y+9, x+3, y-3, **L); cv.create_oval(x+1, y-11, x+11, y-1, **O)
    elif key == "seta":   # chevron: o cartão leva a outra tela
        cv.create_line(x-3, y-6, x+3, y, x-3, y+6, **L)
    elif key == "atualizar":   # seta para baixo entrando na bandeja
        cv.create_line(x, y-10, x, y+3, **L); cv.create_line(x-5, y-2, x, y+3, x+5, y-2, **L)
        cv.create_line(x-10, y+2, x-10, y+9, x+10, y+9, x+10, y+2, **L)
    elif key == "busca":   # lupa
        cv.create_oval(x-8, y-8, x+4, y+4, **O); cv.create_line(x+3, y+3, x+9, y+9, **L)
    elif key == "ram":   # pente de memória
        cv.create_polygon(_round_pts(x-12, y-6, x+12, y+5, 2), smooth=True, fill="", **O)
        for dx in (-7, -1, 5): cv.create_rectangle(x+dx, y-3, x+dx+3, y+1, fill=c, outline=c)
        for dx in (-9, -5, -1, 3, 7, 11): cv.create_line(x+dx-1, y+5, x+dx-1, y+9, **L)
    elif key == "analise":   # linha de pulso
        cv.create_line(x-12, y+1, x-6, y+1, x-3, y-7, x+2, y+8, x+5, y+1, x+12, y+1, **L)
    elif key == "check":
        cv.create_line(x-8, y+1, x-3, y+6, x+8, y-6, **L)
    elif key == "cpu":
        cv.create_polygon(_round_pts(x-8, y-8, x+8, y+8, 3), smooth=True, fill="", **O)
        cv.create_rectangle(x-3, y-3, x+3, y+3, fill=c, outline=c)
        for d in (-4, 0, 4):
            cv.create_line(x+d, y-8, x+d, y-11, **L); cv.create_line(x+d, y+8, x+d, y+11, **L)
            cv.create_line(x-8, y+d, x-11, y+d, **L); cv.create_line(x+8, y+d, x+11, y+d, **L)
    elif key == "gpu":
        cv.create_polygon(_round_pts(x-12, y-7, x+12, y+6, 3), smooth=True, fill="", **O)
        cv.create_oval(x-8, y-4, x+1, y+5, **O); cv.create_oval(x-4, y, x-3, y+1, fill=c, outline=c)
        cv.create_line(x+5, y-3, x+8, y-3, **L); cv.create_line(x+5, y+1, x+8, y+1, **L)
        cv.create_line(x-8, y+6, x-8, y+9, x+3, y+9, x+3, y+6, **L)
    elif key == "wifi":
        for r in (5, 10, 15):
            cv.create_arc(x-r, y+7-r, x+r, y+7+r, start=45, extent=90, style="arc", **O)
        cv.create_oval(x-2, y+6, x+2, y+10, fill=c, outline=c)
    elif key == "ethernet":
        cv.create_line(x-10, y-7, x+10, y-7, x+10, y+4, x+5, y+4, x+5, y+8, x-5, y+8, x-5, y+4, x-10, y+4, x-10, y-7, **L)
        for d in (-5, 0, 5): cv.create_line(x+d, y-7, x+d, y-3, **L)
    elif key == "bluetooth":
        cv.create_line(x-6, y-5, x+6, y+5, x, y+11, x, y-11, x+6, y-5, x-6, y+5, **L)
    elif key == "audio":
        cv.create_line(x-10, y-4, x-5, y-4, x+1, y-9, x+1, y+9, x-5, y+4, x-10, y+4, x-10, y-4, **L)
        for r in (5, 9): cv.create_arc(x+1-r, y-r, x+1+r, y+r, start=-45, extent=90, style="arc", **O)
    elif key == "camera":
        cv.create_polygon(_round_pts(x-11, y-6, x+11, y+9, 4), smooth=True, fill="", **O)
        cv.create_line(x-5, y-6, x-3, y-10, x+3, y-10, x+5, y-6, **L); cv.create_oval(x-5, y-3, x+5, y+7, **O)
    elif key == "mouse":
        cv.create_polygon(_round_pts(x-7, y-11, x+7, y+11, 7), smooth=True, fill="", **O); cv.create_line(x, y-11, x, y-4, **L)
    elif key == "teclado":
        cv.create_polygon(_round_pts(x-12, y-7, x+12, y+7, 3), smooth=True, fill="", **O)
        for dx in (-7, -2, 3, 8):
            for dy in (-3, 1): cv.create_oval(x+dx-1, y+dy-1, x+dx+1, y+dy+1, fill=c, outline=c)
        cv.create_line(x-5, y+4, x+5, y+4, **L)
    elif key == "usb":
        cv.create_line(x, y+9, x, y-8, **L); cv.create_line(x-3, y-6, x, y-10, x+3, y-6, **L)
        cv.create_line(x, y+3, x-6, y-1, x-6, y-3, **L); cv.create_oval(x-8, y-7, x-4, y-3, fill=c, outline=c)
        cv.create_line(x, y+5, x+6, y+1, x+6, y-2, **L); cv.create_rectangle(x+4, y-6, x+8, y-2, fill=c, outline=c)
        cv.create_oval(x-3, y+8, x+3, y+12, fill=c, outline=c)
    elif key == "loja":   # sacola de compras
        cv.create_polygon(_round_pts(x-10, y-4, x+10, y+11, 3), smooth=True, fill="", **O)
        cv.create_line(x-5, y, x-5, y-7, **L); cv.create_line(x+5, y, x+5, y-7, **L)
        cv.create_arc(x-5, y-12, x+5, y-2, start=0, extent=180, style="arc", **O)
    elif key == "impressora":
        cv.create_polygon(_round_pts(x-11, y-3, x+11, y+6, 2), smooth=True, fill="", **O)
        cv.create_line(x-6, y-3, x-6, y-10, x+6, y-10, x+6, y-3, **L); cv.create_rectangle(x-6, y+3, x+6, y+10, fill="", **O)
    elif key == "placa":
        cv.create_polygon(_round_pts(x-10, y-10, x+10, y+10, 3), smooth=True, fill="", **O)
        cv.create_rectangle(x-6, y-6, x-1, y-1, fill=c, outline=c)
        cv.create_line(x+3, y-5, x+6, y-5, **L); cv.create_line(x+3, y-1, x+6, y-1, **L)
        cv.create_line(x-6, y+3, x+6, y+3, **L); cv.create_line(x-6, y+6, x+1, y+6, **L)
    else:
        cv.create_oval(x-10, y-10, x+10, y+10, **O)

class NavItem(tk.Canvas):
    """Item de navegação com fundo realmente arredondado e animação suave."""
    def __init__(self, parent, key, icon, text, on_click, font):
        super().__init__(parent, bg=C["sidebar"], width=SIDEBAR_W, height=round(42 * TEXT_SCALE),
                         highlightthickness=0, bd=0, relief="flat", cursor="hand2")
        self.key, self.on_click = key, on_click
        self.icon_color = C["primary"]   # um destaque só, para a barra não parecer um arco-íris
        self.font = font
        self.text = text
        self.active = False
        self.badge = False   # bolinha verde de novidade, como a de mensagem nova do WhatsApp
        self._t = 0.0
        self._target = 0.0
        self._running = False
        self._anim_job = None
        self._photo = None

        data = ICON_DATA.get(key)
        if data:
            try:
                self._photo = tk.PhotoImage(data=data)
            except tk.TclError:
                self._photo = None
        # Ícone 3D colorido do menu (assets/menu). Sem o arquivo, volta para o desenho de traço.
        self._menu_img = None
        menu_png = resource_path(os.path.join("assets", "menu", f"{key}_{40 if TEXT_SCALE >= 1.2 else 32}.png"))
        if os.path.isfile(menu_png):
            try: self._menu_img = tk.PhotoImage(file=menu_png)
            except tk.TclError: self._menu_img = None

        for seq, fn in (("<Button-1>", self._click),
                        ("<Enter>", self._enter),
                        ("<Leave>", self._leave)):
            self.bind(seq, fn)
        keyboard_focusable(self, self._click, C["sidebar"])
        self.bind("<Configure>", lambda _e: self._redraw(), add="+")

        self._redraw()

    def _click(self, _=None):
        self.on_click(self.key)

    def _enter(self, _=None):
        if not self.active:
            self._target = 1.0
            self._kick()

    def _leave(self, _=None):
        if not self.active:
            self._target = 0.0
            self._kick()

    def set_badge(self, value):
        if self.badge != bool(value): self.badge = bool(value); self._redraw()

    def set_active(self, value):
        self.active = value
        self._target = 1.0 if value else 0.0
        self._kick()

    def _kick(self):
        if not self._running:
            self._running = True
            self._step()

    def _step(self):
        diff = self._target - self._t
        if abs(diff) < 0.04:
            self._t = self._target
            self._running = False
            self._anim_job = None
            self._redraw()
            return
        self._t += diff * 0.3
        self._redraw()
        try:
            self._anim_job = self.after(15, self._step)
        except tk.TclError:
            self._running = False

    def _redraw(self):
        try:
            self.delete("all")
            t = self._t
            hl = int(self.cget("highlightthickness") or 0)
            W, H = self.winfo_width() - 2 * hl, self.winfo_height() - 2 * hl
            if W < 20: W = SIDEBAR_W
            if H < 20: H = int(self.cget("height"))
            # Cartões arredondados discretos e juntos (2 px entre eles). Com o mouse em cima o cartão
            # cresce um pouco (zoom): a margem encolhe de 2 para 0 px e a borda acende no vermelho.
            m = 2 - 2 * t
            x1, y1, x2, y2 = 10 + m, 1 + m, W - 10 - m, H - 1 - m
            if self.active:
                fill = _lerp_color(C["sidebar"], self.icon_color, 0.16 + 0.04 * t)
                border = self.icon_color
            else:
                fill = _lerp_color(_lerp_color(C["sidebar"], C["raised"], 0.3), self.icon_color, 0.07 * t)
                border = _lerp_color(C["sidebar"], self.icon_color, 0.75 * t) if t > 0.02 else ""   # sem borda parado
            round_rect(self, x1, y1, x2, y2, 10, fill=fill, outline=border, width=1)
            if self.active:   # barra de destaque curta dentro do cartão
                cy = (y1 + y2) / 2
                self.create_polygon(_round_pts(x1 + 7, cy - 9, x1 + 11, cy + 9, 2), smooth=True, fill=self.icon_color, outline="")
            mid = H / 2

            # Ícone com leve zoom visual no estado ativo.
            ix = 44
            iy = mid

            if self._menu_img is not None:
                self.create_image(ix, iy, image=self._menu_img)
            elif self.key not in ("personalizar",):
                draw_line_icon(self, self.key, ix, iy, C["secondary"] if self.active else _lerp_color(C["dim"], C["text"], t))
            elif self.key == "ferramentas":   # caixa de ferramentas com chave
                self.create_rectangle(ix-11, iy-7, ix+11, iy+9, outline=self.icon_color, width=2)
                self.create_line(ix-5, iy-7, ix-5, iy-11, fill=self.icon_color, width=2, capstyle="round")
                self.create_line(ix+5, iy-7, ix+5, iy-11, fill=self.icon_color, width=2, capstyle="round")
                self.create_line(ix-4, iy+1, ix+5, iy+1, fill=self.icon_color, width=2, capstyle="round")
                self.create_line(ix+7, iy-3, ix+13, iy-9, fill=self.icon_color, width=2, capstyle="round")
                self.create_oval(ix+10, iy-12, ix+14, iy-8, outline=self.icon_color, width=2)
            elif self.key == "personalizar":   # compatibilidade para configurações antigas
                for dy, kx in ((-8, -5), (0, 6), (8, -2)):
                    y = iy + dy
                    self.create_line(ix-12, y, ix+12, y, fill=self.icon_color, width=2, capstyle="round")
                    self.create_oval(ix+kx-3.5, y-3.5, ix+kx+3.5, y+3.5, fill=C["sidebar"], outline=self.icon_color, width=2)
            else:
                self.create_oval(ix-13, iy-13, ix+13, iy+13,
                                 outline=self.icon_color, width=2)

            # Texto.
            font_size = 11 + (1 if self.active or t > 0.5 else 0)   # o texto cresce junto com o cartão
            weight = "bold" if self.active else "normal"
            fg = C["text"] if self.active else _lerp_color(C["dim"], C["text"], t * .65)
            self.create_text(
                70, mid, text=self.text, anchor="w",
                fill=fg, font=(self.font, font_size, weight)
            )
            if self.badge:   # anel na cor do cartão separa a bolinha do fundo
                bx = x2 - 18
                self.create_oval(bx - 7, mid - 7, bx + 7, mid + 7, fill=fill, outline="")
                self.create_oval(bx - 5, mid - 5, bx + 5, mid + 5, fill=C["ok"], outline="")
        except tk.TclError:
            pass


class SlimBar(tk.Canvas):
    """Barra de rolagem fina e arredondada, nas cores do tema (a do Windows ignora as cores e sai branca)."""
    def __init__(self, parent, bg, command):
        super().__init__(parent, width=10, bg=bg, highlightthickness=0, bd=0)
        self.command, self.pos, self.grab = command, (0.0, 1.0), 0.0
        self.bind("<Configure>", lambda _e: self._draw()); self.bind("<Button-1>", self._press); self.bind("<B1-Motion>", self._drag)
        self.bind("<Enter>", lambda _e: self._draw(C["dim"])); self.bind("<Leave>", lambda _e: self._draw())
    def set(self, first, last): self.pos = (float(first), float(last)); self._draw()
    def _draw(self, color=None):
        self.delete("all"); h = self.winfo_height(); a, b = self.pos
        if h > 20: self.create_line(6, 4 + a * (h - 8), 6, max(4 + a * (h - 8) + 12, 4 + b * (h - 8)), width=5, capstyle="round", fill=color or C["faint"])
    def _press(self, e):
        at, (a, b) = e.y / max(1, self.winfo_height()), self.pos
        self.grab = at - a if a <= at <= b else (b - a) / 2   # clique fora do pegador: pula para lá
        self._drag(e)
    def _drag(self, e): self.command("moveto", max(0.0, e.y / max(1, self.winfo_height()) - self.grab))

class Scrollable(tk.Frame):
    def __init__(self, parent, bg, slim=False):
        super().__init__(parent, bg=bg)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0)
        slot = tk.Frame(self, bg=bg)   # lugar fixo da barra: quando ela aparecia e sumia mudando a largura, a página podia ficar trocando de altura sem parar e travar
        self.bar = tk.Scrollbar(slot, orient="vertical", command=self.canvas.yview, troughcolor=bg, bg=C["border"], bd=0, highlightthickness=0, activebackground=C["faint"], relief="flat", width=10)
        if slim: self.bar.destroy(); self.bar = SlimBar(slot, bg, self.canvas.yview)
        self.body = tk.Frame(self.canvas, bg=bg)
        # Largura provisória até a janela abrir: sem ela a página usa a largura do próprio texto, que quebra pela largura da página, e o ajuste não acaba.
        self.window = self.canvas.create_window((0, 0), window=self.body, anchor="nw", width=900)
        self.canvas.configure(yscrollcommand=self.bar.set)
        slot.configure(width=self.bar.winfo_reqwidth()); slot.pack_propagate(False)
        slot.pack(side="right", fill="y"); self.canvas.pack(side="left", fill="both", expand=True)
        self.bar.pack(side="right", fill="y")
        self.body.bind("<Configure>", self._resize_body)
        self.canvas.bind("<Configure>", self._resize_canvas)
        # Antes: Enter/Leave do canvas ligava e desligava a roda. Passar o mouse sobre uma lista (widget filho)
        # gerava <Leave> no canvas e a roda parava. Agora um único despachante acha a área rolável sob o mouse.
        self.canvas._scroll_owner = self
        if not getattr(Scrollable, "_wheel_installed", False):
            self.canvas.bind_all("<MouseWheel>", Scrollable._dispatch_wheel, add="+")
            self.canvas.bind_all("<FocusIn>", Scrollable._dispatch_focus, add="+"); Scrollable._wheel_installed = True
    def _resize_body(self, _):
        bbox=self.canvas.bbox("all")
        self.canvas.configure(scrollregion=bbox)
        try:
            need_scroll = bool(bbox and bbox[3] > self.canvas.winfo_height()+2)
            if need_scroll:
                if not self.bar.winfo_ismapped(): self.bar.pack(side="right",fill="y")
            else:
                if self.bar.winfo_ismapped(): self.bar.pack_forget()
        except tk.TclError: pass
    def _resize_canvas(self, event):
        self.canvas.itemconfigure(self.window, width=event.width)
        self.after_idle(lambda:self._resize_body(None))
    @staticmethod
    def _dispatch_focus(event):
        """Quem navega pelo Tab vê o controle focado: a página rola até ele."""
        w = event.widget
        try:
            if not isinstance(w, tk.Misc) or not w.winfo_ismapped(): return
        except tk.TclError: return
        node = w
        while node is not None and getattr(node, "_scroll_owner", None) is None: node = getattr(node, "master", None)
        if node is None: return
        owner = node._scroll_owner
        try:
            total = max(1, owner.body.winfo_height()); view = owner.canvas.winfo_height()
            top = w.winfo_rooty() - owner.body.winfo_rooty(); bottom = top + w.winfo_height()
            first = owner.canvas.yview()[0] * total
            if top < first: owner.canvas.yview_moveto(max(0, top - 24) / total)
            elif bottom > first + view: owner.canvas.yview_moveto(max(0, bottom - view + 24) / total)
        except tk.TclError: pass

    @staticmethod
    def _dispatch_wheel(event):
        try: w = event.widget.winfo_containing(event.x_root, event.y_root)
        except (tk.TclError, AttributeError, KeyError): return
        while w is not None:
            owner = getattr(w, "_scroll_owner", None)
            if owner is not None:
                if owner.bar.winfo_ismapped(): owner._wheel(event)   # só rola o que tem mais conteúdo que a tela
                return
            w = getattr(w, "master", None)

    def _wheel(self, event):
        step = -event.delta / 120
        if step and abs(step) < 1: step = 1 if step > 0 else -1   # touchpad de precisão
        self.canvas.yview_scroll(int(step), "units")

def section_rows(items, cols):
    """Divide as seções em linhas equilibradas (5 em 3 colunas = 3 + 2; 4 = 2 + 2). `items`: [(seção, linha inteira?)], na ordem."""
    rows, run = [], []
    def flush():
        n = -(-len(run) // cols); base, extra = divmod(len(run), n) if n else (0, 0)
        for i in range(n): rows.append([run.pop(0) for _ in range(base + (i < extra))])
    for item, wide in items:
        if wide: flush(); rows.append([item])
        else: run.append(item)
    flush()
    return rows

def pack_cards(heights, cols):
    """Encaixa cartões de alturas diferentes sem deixar vazio dentro deles: os pequenos se empilham ao lado do grande.
    Devolve faixas; cada faixa é uma lista de colunas, e cada coluna uma lista de índices. A ordem das faixas segue a original."""
    def band(items, k):
        """Melhor divisão de `items` em k colunas: (custo, colunas)."""
        best = None
        for pick in itertools.product(range(k), repeat=len(items)):
            if list(dict.fromkeys(pick)) != list(range(k)): continue   # o primeiro cartão fica na primeira coluna, e nenhuma coluna vazia
            columns = [[i for i, c in zip(items, pick) if c == n] for n in range(k)]
            sums = [sum(heights[i] for i in c) for c in columns]; tall = max(sums)
            # Vazio grande num cartão só pesa muito mais que um pouco em cada um (por isso o quadrado).
            cost = sum((tall - s) ** 2 / len(c) for s, c in zip(sums, columns)) + 900 * (len(items) - k) + 600 * (cols - k)
            if best is None or cost < best[0]: best = (cost, columns)
        return best
    n = len(heights); plan = [(0, [])] + [None] * n
    for end in range(1, n + 1):
        for size in range(1, min(6, end) + 1):
            items = list(range(end - size, end))
            for k in range(1, min(cols, size) + 1):
                cost, columns = band(items, k)
                if k == 1 and cols > 1 and n > 1: cost += 9000   # um cartão pequeno esticado na linha inteira também é vazio
                cost += plan[end - size][0]
                if plan[end] is None or cost < plan[end][0]: plan[end] = (cost, plan[end - size][1] + [columns])
    return plan[n][1]

class CardGrid:
    """Cartões em até 3 colunas. As linhas são divididas no pack(), já sabendo quantos são: nenhuma termina com buraco."""
    def __init__(self, parent, cols, bg=C["bg"], pad=6):
        self.frame = tk.Frame(parent, bg=bg)
        self.cols = max(1, min(3, cols)); self.pad = pad; self._cells = []
    def add(self, builder):
        cell = tk.Frame(self.frame, bg=self.frame.cget("bg")); self._cells.append(cell)
        builder(cell)
    def pack(self, **kw):
        for row in section_rows([(c, False) for c in self._cells], self.cols):
            # Um quadro por linha: com colunas mescladas (columnspan) o Tk deixava larguras desiguais e às vezes não parava de recalcular.
            line = tk.Frame(self.frame, bg=self.frame.cget("bg")); line.pack(fill="x")
            for i, cell in enumerate(row):
                line.columnconfigure(i, weight=1, uniform="g")
                cell.grid(in_=line, row=0, column=i, padx=self.pad, pady=self.pad, sticky="nsew"); cell.lift()
        self.frame.pack(**kw)
        return self.frame

# --------------------------------------------------------------------------
# Monitor de CPU / RAM ao vivo
# --------------------------------------------------------------------------


# Exporta tudo (inclusive nomes com _) para os módulos seguintes: o código veio de um arquivo só.
__all__ = [n for n in list(globals()) if not n.startswith("__")]
