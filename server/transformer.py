# convert data and a transformer (both in json format) to an output file

import re

def transform(data, transformer):
	if isinstance(transformer, str):
		return transformer
	if isinstance(transformer, list):
		return ''.join(transform(data, sub_transformer) for sub_transformer in transformer)
	match transformer['kind']:
		case 'format':
			return format_data(evaluate(data, transformer['expr']), transformer.get('format', 'raw'))
		case 'foreach':
			arr = get_path(data, transformer['key'])
			results = []
			for val in arr:
				data = set_path(data, transformer['key'], val)
				results.append(transform(data, transformer['inner']))
			data = set_path(data, transformer['key'], arr)
			return transformer.get('sep', '').join(results)
		case 'filter':
			return transform(evaluate(data, transformer['expr']), transformer['inner'])
		case 'condition':
			for cond,sub_transformer in transformer['cases']:
				if evaluate(data, cond):
					return transform(data, sub_transformer)
			return transform(data, transformer.get('default', ''))

def get_path(data, key):
	x = data
	for k in key:
		x = x[k]
	return x

def set_path(data, key, value):
	if len(key) == 0:
		return value
	x = data
	for k in key[:-1]:
		x = x[k]
	x[key[-1]] = value
	return data

def evaluate(data, expr):
	return eval(expr)

def format_data(data, formatter):
	match formatter:
		case 'raw':
			return data
		case 'str':
			return str(data)
		case 'links':
			def tolink(m):
				text,href = m[1], m[2]
				print('link', m, text, href)
				return f'<a href = "{href}">{text}</a>'
			return re.sub(r'\[([^]]*)\]\(([^)]*)\)', tolink, data)